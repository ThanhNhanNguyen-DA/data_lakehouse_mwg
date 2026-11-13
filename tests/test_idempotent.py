"""Dựng Silver/Gold hai lần liên tiếp từ cùng fs_extracted_raw -> dữ liệu giống hệt (so hash từng bảng).

Đọc dữ liệu thật (fs_extracted_raw, manifest, config) nhưng chỉ ghi vào thư mục tạm. Bỏ qua khi chưa bóc tách.
"""
import hashlib

import duckdb
import polars as pl
import pytest
from deltalake import DeltaTable

from src.common.paths import ROOT
from src.transform import bronze_to_silver as S
from src.transform import silver_to_gold as G

pytestmark = pytest.mark.skipif(not DeltaTable.is_deltatable(str(S.RAW_TABLE)), reason="chưa có fs_extracted_raw")
GOLD_TABLES = ("fact_financial", "dim_date", "dim_account", "dim_chain")


def table_hash(df: pl.DataFrame) -> str:
    """Hash nội dung, không phụ thuộc thứ tự dòng/cột; bỏ loaded_at (thời điểm ghi, khác nhau mỗi lần)."""
    df = df.drop([c for c in ("loaded_at",) if c in df.columns])
    cols = sorted(df.columns)
    return hashlib.sha256(df.select(cols).sort(cols, nulls_last=True).write_csv().encode()).hexdigest()


def test_dung_silver_gold_hai_lan_giong_het(tmp_path):
    silver = tmp_path / "silver"
    S.merge_silver(S.build_silver(S.build_candidates()[0])[0], silver)
    v1, h1 = DeltaTable(str(silver)).version(), table_hash(pl.read_delta(str(silver)))
    res = S.merge_silver(S.build_silver(S.build_candidates()[0])[0], silver)
    assert (res.get("num_target_rows_inserted", 0), res.get("num_target_rows_updated", 0),
            res.get("num_target_rows_deleted", 0)) == (0, 0, 0)
    assert DeltaTable(str(silver)).version() == v1  # lần hai không tạo phiên bản mới
    assert table_hash(pl.read_delta(str(silver))) == h1

    data = pl.read_delta(str(silver))
    gold, snaps = [], []
    for run in (1, 2):
        G.write_gold(data, tmp_path / "gold")
        gold.append({t: table_hash(pl.read_delta(str(tmp_path / "gold" / t))) for t in GOLD_TABLES})
        db = tmp_path / f"snap{run}.duckdb"
        G.export_snapshot(tmp_path / "gold", silver, ROOT / "data" / "_state" / "manifest.parquet", db)
        con = duckdb.connect(str(db), read_only=True)
        snaps.append({t: table_hash(con.sql(f"SELECT * FROM {t}").pl())
                      for t in (*GOLD_TABLES, "silver_fin_statement_long", "v_kpi_quarter", "v_kpi_year")})
        con.close()
    assert gold[0] == gold[1]
    assert snaps[0] == snaps[1]
