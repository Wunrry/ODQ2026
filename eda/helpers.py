from __future__ import annotations

from typing import Any

import duckdb


def fetch_rows(con: duckdb.DuckDBPyConnection, query: str) -> list[dict[str, Any]]:
    cursor = con.execute(query)
    columns = [item[0] for item in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]


def format_int(value: float | int) -> str:
    return f"{int(round(float(value))):,}"


def format_pct(numerator: float, denominator: float) -> str:
    if denominator == 0:
        return "0.0%"
    return f"{100.0 * numerator / denominator:.1f}%"
