"""Nhật ký vận hành: bảng Delta data/silver/_meta/pipeline_runs, một dòng mỗi lượt run_pipeline.py.

Cột: run_id, started_at, finished_at, mode, new_docs, số dòng và phiên bản Delta của từng bảng chính, tỷ lệ qua
critical B01/B02/B03, status (success / no_new_docs / missing_bronze / failed), message.
"""
from __future__ import annotations

from pathlib import Path

import polars as pl
import pyarrow as pa
from deltalake import DeltaTable, write_deltalake

from src.common.paths import GOLD_DIR, SILVER_DIR

RUNS_TABLE = SILVER_DIR / "_meta" / "pipeline_runs"
TABLES = {"fs_extracted_raw": SILVER_DIR / "fs_extracted_raw", "fin_statement_long": SILVER_DIR / "fin_statement_long",
          "fact_financial": GOLD_DIR / "fact_financial"}
SCHEMA = pa.schema(
    [("run_id", pa.string()), ("started_at", pa.timestamp("us")), ("finished_at", pa.timestamp("us")),
     ("mode", pa.string()), ("new_docs", pa.int32())]
    + [(f"rows_{t}", pa.int64()) for t in TABLES] + [(f"version_{t}", pa.int64()) for t in TABLES]
    + [("critical_b01", pa.float64()), ("critical_b02", pa.float64()), ("critical_b03", pa.float64()),
       ("status", pa.string()), ("message", pa.string())])


def table_stats(tables: dict[str, Path] = TABLES) -> dict:
    """{rows_<bảng>, version_<bảng>} của các bảng Delta đang có (bảng chưa có -> None)."""
    out = {}
    for name, path in tables.items():
        ok = DeltaTable.is_deltatable(str(path))
        out[f"rows_{name}"] = pl.read_delta(str(path)).height if ok else None
        out[f"version_{name}"] = DeltaTable(str(path)).version() if ok else None
    return out


def record_run(row: dict, path: Path = RUNS_TABLE) -> None:
    """Ghi thêm một dòng (append) vào bảng nhật ký; cột thiếu trong row để null."""
    path.parent.mkdir(parents=True, exist_ok=True)
    write_deltalake(str(path), pa.Table.from_pylist([{f.name: row.get(f.name) for f in SCHEMA}], schema=SCHEMA),
                    mode="append")
