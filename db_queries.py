"""Local SQLite database resolver and cached read-only analytical queries."""

import datetime
import os
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd
import streamlit as st

from constants import SORT_OPTIONS


@st.cache_resource(show_spinner=False)
def resolve_database_path() -> Tuple[Optional[str], str]:
    """
    Resolve the single fixed local SQLite database path.
    Priority:
      1. Explicit RESEARCHER_DB_PATH environment variable (if set and file exists)
      2. ./researchers_prod.db (project root)
      3. ./data/researchers_prod.db
      4. ./data/researchers.db and ./researchers.db
    Returns:
      (resolved_path_or_None, source_mode_description)
    """
    explicit_path = (os.environ.get("RESEARCHER_DB_PATH") or "").strip()
    if explicit_path and os.path.isfile(explicit_path):
        return os.path.abspath(explicit_path), "configured_path"

    app_dir = os.path.dirname(os.path.abspath(__file__))
    candidates = [
        os.path.join(app_dir, "researchers_prod.db"),
        os.path.join(app_dir, "data", "researchers_prod.db"),
        os.path.join(app_dir, "data", "researchers.db"),
        os.path.join(app_dir, "researchers.db"),
    ]
    for path in candidates:
        if os.path.isfile(path):
            return os.path.abspath(path), "local_snapshot"

    return None, "missing"


def get_db_connection(db_path: str) -> sqlite3.Connection:
    """Open SQLite database in strict read-only mode tuned for analytics."""
    db_uri = f"{Path(db_path).resolve().as_uri()}?mode=ro"
    conn = sqlite3.connect(
        db_uri,
        uri=True,
        timeout=20.0,
    )
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA query_only = ON;")
    conn.execute("PRAGMA cache_size = -64000;")  # ~64 MB RAM cache
    conn.execute("PRAGMA temp_store = MEMORY;")
    return conn


@st.cache_data(show_spinner=False)
def load_database_overview(db_path: str) -> Dict[str, Any]:
    """
    Compute high-level database statistics once per static snapshot.
    Uses single-pass aggregations and avoids scanning massive edge tables.
    """
    conn = get_db_connection(db_path)
    overview: Dict[str, Any] = {}
    try:
        # 1. Single-pass summary over researchers
        row = conn.execute(
            """
            SELECT
                COUNT(*) AS ai_researchers,
                COUNT(DISTINCT CASE WHEN country IS NOT NULL AND country != '' AND country != 'UNKNOWN' THEN country END) AS countries_count,
                COUNT(DISTINCT CASE WHEN institution IS NOT NULL AND institution != '' THEN institution END) AS institutions_count,
                SUM(CASE WHEN total_citations >= 10000 THEN 1 ELSE 0 END) AS high_impact_count,
                SUM(CASE WHEN orcid IS NOT NULL AND orcid != '' THEN 1 ELSE 0 END) AS orcid_count,
                MAX(updated_at) AS last_updated,
                MIN(created_at) AS first_created
            FROM researchers;
            """
        ).fetchone()

        overview["ai_researchers"] = int(row["ai_researchers"] or 0)
        overview["countries_count"] = int(row["countries_count"] or 0)
        overview["institutions_count"] = int(row["institutions_count"] or 0)
        overview["high_impact_count"] = int(row["high_impact_count"] or 0)
        overview["orcid_count"] = int(row["orcid_count"] or 0)
        overview["last_updated_raw"] = row["last_updated"]

        # Parse snapshot date & determine full-year trend window
        snapshot_dt = None
        if row["last_updated"]:
            try:
                snapshot_dt = datetime.datetime.fromisoformat(str(row["last_updated"]).replace("Z", ""))
            except ValueError:
                snapshot_dt = None
        if snapshot_dt is None:
            snapshot_dt = datetime.datetime.fromtimestamp(os.path.getmtime(db_path))

        overview["snapshot_date_str"] = snapshot_dt.strftime("%d.%m.%Y")
        overview["snapshot_datetime_str"] = snapshot_dt.strftime("%Y-%m-%d %H:%M")
        overview["recent_year"] = snapshot_dt.year - 1
        overview["prior_year"] = snapshot_dt.year - 2

        # 2. Trend breakdown across the entire researchers table
        trend_rows = conn.execute(
            """
            SELECT COALESCE(citation_trend, 'stable') AS trend, COUNT(*) AS cnt
            FROM researchers
            GROUP BY citation_trend;
            """
        ).fetchall()
        overview["trend_counts"] = {r["trend"]: int(r["cnt"]) for r in trend_rows}

        # 3. Total classified researchers breakdown from crawl_queue
        tables = {
            r[0]
            for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table';"
            ).fetchall()
        }
        pruned_non_ai = 0
        pruned_low_cit = 0
        ai_qualified_queue = overview["ai_researchers"]

        if "crawl_queue" in tables:
            q_rows = conn.execute(
                "SELECT status, COUNT(*) AS cnt FROM crawl_queue GROUP BY status;"
            ).fetchall()
            q_map = {r["status"]: int(r["cnt"]) for r in q_rows}
            pruned_non_ai = q_map.get("pruned_non_ai", 0)
            pruned_low_cit = q_map.get("pruned_low_cit", 0)
            q_ai = q_map.get("cataloged", 0) + q_map.get("completed", 0)
            if q_ai > 0:
                ai_qualified_queue = max(overview["ai_researchers"], q_ai)

        total_classified = ai_qualified_queue + pruned_non_ai + pruned_low_cit
        overview["total_classified"] = total_classified
        overview["pruned_non_ai"] = pruned_non_ai
        overview["pruned_low_cit"] = pruned_low_cit

    finally:
        conn.close()
    return overview


@st.cache_data(show_spinner=False)
def load_country_distribution(db_path: str) -> pd.DataFrame:
    """Aggregate researcher counts, citations, and h-index by country."""
    conn = get_db_connection(db_path)
    try:
        query = """
        SELECT
            country,
            COUNT(*) AS count,
            SUM(total_citations) AS total_citations,
            ROUND(AVG(total_citations), 1) AS avg_citations,
            ROUND(AVG(h_index), 1) AS avg_h_index
        FROM researchers
        WHERE country IS NOT NULL AND country != '' AND country != 'UNKNOWN'
        GROUP BY country
        ORDER BY count DESC;
        """
        return pd.read_sql_query(query, conn)
    finally:
        conn.close()


@st.cache_data(show_spinner=False, max_entries=128)
def load_top_institutions(
    db_path: str,
    country_codes: Optional[Tuple[str, ...]] = None,
    limit: int = 20,
) -> pd.DataFrame:
    """Aggregate leading AI research institutions globally or within a country/region."""
    conn = get_db_connection(db_path)
    try:
        clauses = ["institution IS NOT NULL", "institution != ''"]
        params: List[Any] = []
        if country_codes:
            placeholders = ",".join(["?"] * len(country_codes))
            clauses.append(f"country IN ({placeholders})")
            params.extend(country_codes)

        where_sql = " AND ".join(clauses)
        query = f"""
        SELECT
            institution,
            country,
            COUNT(*) AS researchers_count,
            SUM(total_citations) AS total_citations,
            ROUND(AVG(h_index), 1) AS avg_h_index,
            SUM(CASE WHEN citation_trend IN ('accelerating', 'growing') THEN 1 ELSE 0 END) AS growing_count
        FROM researchers
        WHERE {where_sql}
        GROUP BY institution, country
        ORDER BY researchers_count DESC, total_citations DESC
        LIMIT ?;
        """
        params.append(limit)
        return pd.read_sql_query(query, conn, params=params)
    finally:
        conn.close()


@st.cache_data(show_spinner=False, max_entries=128)
def load_impact_sample(
    db_path: str,
    country_codes: Optional[Tuple[str, ...]] = None,
    limit: int = 350,
) -> pd.DataFrame:
    """Load top cited researchers for impact scatter visualization."""
    conn = get_db_connection(db_path)
    try:
        clauses = ["1=1"]
        params: List[Any] = []
        if country_codes:
            placeholders = ",".join(["?"] * len(country_codes))
            clauses.append(f"country IN ({placeholders})")
            params.extend(country_codes)
        where_sql = " AND ".join(clauses)
        query = f"""
        SELECT
            author_id,
            name,
            institution,
            country,
            total_citations,
            h_index,
            works_count,
            ai_topic_ratio,
            citation_trend,
            citation_growth_pct
        FROM researchers
        WHERE {where_sql}
        ORDER BY total_citations DESC
        LIMIT ?;
        """
        params.append(limit)
        return pd.read_sql_query(query, conn, params=params)
    finally:
        conn.close()


@st.cache_data(show_spinner=False, max_entries=128)
def load_researchers_page(
    db_path: str,
    filters: Dict[str, Any],
    sort_by: str = "total_citations",
    sort_order: str = "DESC",
    page_size: int = 50,
    page: int = 1,
) -> Tuple[int, pd.DataFrame]:
    """Execute dynamic multi-criteria filter, sort, and server-side pagination query."""
    conn = get_db_connection(db_path)
    try:
        clauses = ["1=1"]
        params: List[Any] = []
        needs_seed_join = False
        seed_id_param = None
        seed_max_hops = None

        # 1. Global search (name, institution, or exact OpenAlex ID)
        search_q = (filters.get("search_query") or "").strip()
        if search_q:
            if search_q.upper().startswith("A") and search_q[1:].isdigit():
                clauses.append("r.author_id = ?")
                params.append(search_q.upper())
            else:
                wild = f"%{search_q}%"
                clauses.append("(r.name LIKE ? OR r.institution LIKE ?)")
                params.extend([wild, wild])

        # 2. Country / Region
        country_filter = filters.get("country")
        if country_filter and country_filter != "All":
            if isinstance(country_filter, (list, tuple)):
                if len(country_filter) == 1:
                    clauses.append("r.country = ?")
                    params.append(country_filter[0])
                elif len(country_filter) > 1:
                    placeholders = ",".join(["?"] * len(country_filter))
                    clauses.append(f"r.country IN ({placeholders})")
                    params.extend(country_filter)
            else:
                clauses.append("r.country = ?")
                params.append(country_filter)

        # 3. Institution keyword
        inst_kw = (filters.get("institution_keyword") or "").strip()
        if inst_kw:
            clauses.append("r.institution LIKE ?")
            params.append(f"%{inst_kw}%")

        # 4. Citations range
        if filters.get("min_citations") is not None and int(filters["min_citations"]) > 0:
            clauses.append("r.total_citations >= ?")
            params.append(int(filters["min_citations"]))
        if filters.get("max_citations") is not None and int(filters["max_citations"]) > 0:
            clauses.append("r.total_citations <= ?")
            params.append(int(filters["max_citations"]))

        # 5. h-index range
        if filters.get("min_h_index") is not None and int(filters["min_h_index"]) > 0:
            clauses.append("r.h_index >= ?")
            params.append(int(filters["min_h_index"]))
        if filters.get("max_h_index") is not None and int(filters["max_h_index"]) > 0:
            clauses.append("r.h_index <= ?")
            params.append(int(filters["max_h_index"]))

        # 6. Citation trends
        trend_val = filters.get("trend")
        if trend_val:
            if isinstance(trend_val, (list, tuple)) and len(trend_val) > 0:
                placeholders = ",".join(["?"] * len(trend_val))
                clauses.append(f"r.citation_trend IN ({placeholders})")
                params.extend(trend_val)
            elif isinstance(trend_val, str) and trend_val != "All":
                clauses.append("r.citation_trend = ?")
                params.append(trend_val)

        # 7. Citation growth %
        if filters.get("min_growth_pct") is not None:
            clauses.append("r.citation_growth_pct >= ?")
            params.append(float(filters["min_growth_pct"]))
        if filters.get("max_growth_pct") is not None:
            clauses.append("r.citation_growth_pct <= ?")
            params.append(float(filters["max_growth_pct"]))

        # 8. Publications count range
        if filters.get("min_works") is not None and int(filters["min_works"]) > 0:
            clauses.append("r.works_count >= ?")
            params.append(int(filters["min_works"]))
        if filters.get("max_works") is not None and int(filters["max_works"]) > 0:
            clauses.append("r.works_count <= ?")
            params.append(int(filters["max_works"]))

        # 9. Min AI focus ratio (0.0 - 1.0)
        if filters.get("min_ai_ratio") is not None and float(filters["min_ai_ratio"]) > 0:
            clauses.append("r.ai_topic_ratio >= ?")
            params.append(float(filters["min_ai_ratio"]))

        # 10. Verified ORCID
        if filters.get("has_orcid"):
            clauses.append("r.orcid IS NOT NULL AND r.orcid != ''")

        # 11. Topic keyword
        topic_kw = (filters.get("topic_keyword") or "").strip()
        if topic_kw:
            clauses.append("r.ai_topics LIKE ?")
            params.append(f"%{topic_kw}%")

        # 12. Pioneer seed distance
        if filters.get("seed_id") and filters.get("max_hops") is not None:
            needs_seed_join = True
            seed_id_param = filters["seed_id"]
            seed_max_hops = int(filters["max_hops"])

        join_sql = ""
        where_params = list(params)
        if needs_seed_join:
            join_sql = "JOIN author_seed_distances d ON r.author_id = d.author_id"
            clauses.append("d.seed_id = ? AND d.distance <= ?")
            where_params.extend([seed_id_param, seed_max_hops])

        where_sql = " AND ".join(clauses)

        count_sql = f"SELECT COUNT(*) FROM researchers r {join_sql} WHERE {where_sql};"
        total_count = int(conn.execute(count_sql, where_params).fetchone()[0])

        sort_spec = SORT_OPTIONS.get(sort_by, SORT_OPTIONS["total_citations"])
        order_col = sort_spec["sql_col"]
        order_dir = "DESC" if str(sort_order).upper() == "DESC" else "ASC"
        offset = max(0, (page - 1) * page_size)

        # Deterministic tie-breaker on total_citations DESC
        secondary_order = "" if order_col == "r.total_citations" else ", r.total_citations DESC"

        data_sql = f"""
        SELECT
            r.author_id,
            r.name,
            r.institution,
            r.country,
            r.total_citations,
            r.citations_recent_year,
            r.citations_prior_year,
            r.h_index,
            r.i10_index,
            r.two_yr_mean_citedness,
            r.works_count,
            r.ai_works_count,
            r.ai_topic_ratio,
            r.citation_trend,
            r.citation_growth_pct,
            r.orcid
        FROM researchers r
        {join_sql}
        WHERE {where_sql}
        ORDER BY {order_col} {order_dir} NULLS LAST{secondary_order}
        LIMIT ? OFFSET ?;
        """
        df = pd.read_sql_query(data_sql, conn, params=where_params + [page_size, offset])
        return total_count, df
    finally:
        conn.close()


@st.cache_data(show_spinner=False, max_entries=128)
def load_author_profile(db_path: str, author_id: str) -> Dict[str, Any]:
    """Fetch complete profile, yearly stats, seed distances, and top co-authors."""
    conn = get_db_connection(db_path)
    try:
        row = conn.execute(
            "SELECT * FROM researchers WHERE author_id = ?;", (author_id,)
        ).fetchone()
        if not row:
            return {}
        profile = dict(row)

        cur = conn.execute(
            """
            SELECT year, works_count, citations_count
            FROM author_yearly_stats
            WHERE author_id = ?
            ORDER BY year ASC;
            """,
            (author_id,),
        )
        profile["yearly_stats"] = [dict(r) for r in cur.fetchall()]

        cur = conn.execute(
            """
            SELECT seed_id, distance
            FROM author_seed_distances
            WHERE author_id = ?
            ORDER BY distance ASC, seed_id ASC;
            """,
            (author_id,),
        )
        profile["seed_distances"] = [dict(r) for r in cur.fetchall()]

        cur = conn.execute(
            """
            SELECT
                c.coauthor_id,
                COALESCE(r.name, q.name, 'Nieznany') AS name,
                r.institution,
                r.country,
                r.total_citations,
                r.h_index,
                c.shared_works_count
            FROM coauthorships c
            LEFT JOIN researchers r ON r.author_id = c.coauthor_id
            LEFT JOIN crawl_queue q ON q.author_id = c.coauthor_id
            WHERE c.author_id = ?
            ORDER BY c.shared_works_count DESC
            LIMIT 25;
            """,
            (author_id,),
        )
        profile["coauthors"] = [dict(r) for r in cur.fetchall()]
        return profile
    finally:
        conn.close()


@st.cache_data(show_spinner=False, max_entries=128)
def load_seed_distance_for_seed(db_path: str, seed_id: str) -> pd.DataFrame:
    """Covering-index query for degrees of separation from a selected AI pioneer."""
    conn = get_db_connection(db_path)
    try:
        query = """
        SELECT distance, COUNT(*) AS count
        FROM author_seed_distances
        WHERE seed_id = ?
        GROUP BY distance
        ORDER BY distance ASC;
        """
        return pd.read_sql_query(query, conn, params=(seed_id,))
    finally:
        conn.close()


@st.cache_data(show_spinner=False, max_entries=128)
def load_top_researcher_in_country(db_path: str, country_code: str = "PL") -> Optional[str]:
    """Return the display name of the highest-cited researcher in a given country (indexed)."""
    conn = get_db_connection(db_path)
    try:
        row = conn.execute(
            """
            SELECT name
            FROM researchers
            WHERE country = ?
            ORDER BY total_citations DESC
            LIMIT 1;
            """,
            (country_code,),
        ).fetchone()
        return str(row["name"]) if row and row["name"] else None
    finally:
        conn.close()


@st.cache_data(show_spinner=False, max_entries=128)
def search_researcher_candidates(db_path: str, query_term: str) -> List[Dict[str, Any]]:
    """Fast researcher search by name or OpenAlex author ID."""
    if not query_term or len(query_term.strip()) < 2:
        return []
    conn = get_db_connection(db_path)
    try:
        term = query_term.strip()
        if term.upper().startswith("A") and term[1:].isdigit():
            q = """
            SELECT author_id, name, country, institution, total_citations, h_index
            FROM researchers
            WHERE author_id = ?;
            """
            df = pd.read_sql_query(q, conn, params=(term.upper(),))
        else:
            q = """
            SELECT author_id, name, country, institution, total_citations, h_index
            FROM researchers
            WHERE name LIKE ?
            ORDER BY total_citations DESC
            LIMIT 15;
            """
            df = pd.read_sql_query(q, conn, params=(f"%{term}%",))
        return df.to_dict(orient="records")
    finally:
        conn.close()


@st.cache_data(show_spinner=False, max_entries=128)
def load_dense_core_collaborations(
    db_path: str, top_author_count: int = 60, min_shared: int = 2, max_edges: int = 220
) -> pd.DataFrame:
    """Fetch collaborative network strictly among top N global researchers."""
    conn = get_db_connection(db_path)
    try:
        query = f"""
        WITH top_pool AS (
            SELECT author_id, name, country, institution, total_citations, h_index
            FROM researchers
            ORDER BY total_citations DESC
            LIMIT {int(top_author_count)}
        )
        SELECT
            a1.author_id AS id_1,
            a1.name AS author_1,
            a1.country AS country_1,
            a1.institution AS inst_1,
            a1.total_citations AS cit_1,
            a1.h_index AS h_1,
            a2.author_id AS id_2,
            a2.name AS author_2,
            a2.country AS country_2,
            a2.institution AS inst_2,
            a2.total_citations AS cit_2,
            a2.h_index AS h_2,
            c.shared_works_count
        FROM coauthorships c
        JOIN top_pool a1 ON c.author_id = a1.author_id
        JOIN top_pool a2 ON c.coauthor_id = a2.author_id
        WHERE c.author_id < c.coauthor_id
          AND c.shared_works_count >= {int(min_shared)}
        ORDER BY c.shared_works_count DESC
        LIMIT {int(max_edges)};
        """
        return pd.read_sql_query(query, conn)
    finally:
        conn.close()


@st.cache_data(show_spinner=False, max_entries=128)
def load_country_collaborations(
    db_path: str,
    country_codes: Tuple[str, ...],
    top_author_count: int = 75,
    min_shared: int = 2,
    max_edges: int = 220,
) -> pd.DataFrame:
    """Fetch co-authorship network among top researchers in selected country/region."""
    conn = get_db_connection(db_path)
    try:
        placeholders = ",".join(["?"] * len(country_codes))
        query = f"""
        WITH regional_pool AS (
            SELECT author_id, name, country, institution, total_citations, h_index
            FROM researchers
            WHERE country IN ({placeholders})
            ORDER BY total_citations DESC
            LIMIT {int(top_author_count)}
        )
        SELECT
            a1.author_id AS id_1,
            a1.name AS author_1,
            a1.country AS country_1,
            a1.institution AS inst_1,
            a1.total_citations AS cit_1,
            a1.h_index AS h_1,
            a2.author_id AS id_2,
            a2.name AS author_2,
            a2.country AS country_2,
            a2.institution AS inst_2,
            a2.total_citations AS cit_2,
            a2.h_index AS h_2,
            c.shared_works_count
        FROM coauthorships c
        JOIN regional_pool a1 ON c.author_id = a1.author_id
        JOIN regional_pool a2 ON c.coauthor_id = a2.author_id
        WHERE c.author_id < c.coauthor_id
          AND c.shared_works_count >= {int(min_shared)}
        ORDER BY c.shared_works_count DESC
        LIMIT {int(max_edges)};
        """
        return pd.read_sql_query(query, conn, params=list(country_codes))
    finally:
        conn.close()


@st.cache_data(show_spinner=False, max_entries=128)
def load_ego_collaborations(
    db_path: str,
    author_id: str,
    max_coauthors: int = 40,
    min_shared: int = 1,
    max_edges: int = 220,
) -> pd.DataFrame:
    """Fetch 1-hop ego-network around a chosen researcher, including inter-coauthor links."""
    conn = get_db_connection(db_path)
    try:
        query = f"""
        WITH ego_neighbors AS (
            SELECT coauthor_id AS author_id
            FROM coauthorships
            WHERE author_id = ? AND shared_works_count >= {int(min_shared)}
            ORDER BY shared_works_count DESC
            LIMIT {int(max_coauthors)}
        ),
        ego_pool_ids AS (
            SELECT ? AS author_id
            UNION
            SELECT author_id FROM ego_neighbors
        ),
        ego_pool AS (
            SELECT r.author_id, r.name, r.country, r.institution, r.total_citations, r.h_index
            FROM researchers r
            JOIN ego_pool_ids p ON r.author_id = p.author_id
        )
        SELECT
            a1.author_id AS id_1,
            a1.name AS author_1,
            a1.country AS country_1,
            a1.institution AS inst_1,
            a1.total_citations AS cit_1,
            a1.h_index AS h_1,
            a2.author_id AS id_2,
            a2.name AS author_2,
            a2.country AS country_2,
            a2.institution AS inst_2,
            a2.total_citations AS cit_2,
            a2.h_index AS h_2,
            c.shared_works_count
        FROM coauthorships c
        JOIN ego_pool a1 ON c.author_id = a1.author_id
        JOIN ego_pool a2 ON c.coauthor_id = a2.author_id
        WHERE c.author_id < c.coauthor_id
          AND c.shared_works_count >= {int(min_shared)}
        ORDER BY c.shared_works_count DESC
        LIMIT {int(max_edges)};
        """
        return pd.read_sql_query(query, conn, params=[author_id, author_id])
    finally:
        conn.close()


@st.cache_data(show_spinner=False, max_entries=128)
def load_top_collaborations(
    db_path: str, top_author_count: int = 100, min_shared: int = 5, max_edges: int = 180
) -> pd.DataFrame:
    """Fetch strongest global co-authorship partnerships anchored on top cited authors."""
    conn = get_db_connection(db_path)
    try:
        query = f"""
        WITH top_authors AS (
            SELECT author_id, name, country, institution, total_citations, h_index
            FROM researchers
            ORDER BY total_citations DESC
            LIMIT {int(top_author_count)}
        )
        SELECT
            ta.author_id AS id_1,
            ta.name AS author_1,
            ta.country AS country_1,
            ta.institution AS inst_1,
            ta.total_citations AS cit_1,
            ta.h_index AS h_1,
            r2.author_id AS id_2,
            r2.name AS author_2,
            r2.country AS country_2,
            r2.institution AS inst_2,
            r2.total_citations AS cit_2,
            r2.h_index AS h_2,
            c.shared_works_count
        FROM top_authors ta
        JOIN coauthorships c ON ta.author_id = c.author_id
        JOIN researchers r2 ON c.coauthor_id = r2.author_id
        WHERE c.author_id < c.coauthor_id
          AND c.shared_works_count >= {int(min_shared)}
        ORDER BY c.shared_works_count DESC
        LIMIT {int(max_edges)};
        """
        return pd.read_sql_query(query, conn)
    finally:
        conn.close()
