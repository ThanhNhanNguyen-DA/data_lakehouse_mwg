"""Data contract: config/contracts/*.yaml khai báo schema (tên cột, kiểu Polars, nullable, khóa) của mỗi bảng
Silver/Gold; so với bảng thật. Bảng chưa dựng trên máy này thì bỏ qua (vd. clone mới chưa chạy pipeline).

Đổi schema có chủ đích: sửa contract trong cùng commit (test trượt nhắc việc đó)."""
from pathlib import Path

import polars as pl
import pytest
import yaml
from deltalake import DeltaTable

from src.common.paths import ROOT

CONTRACTS = sorted((ROOT / "config" / "contracts").glob("*.yaml"))


def _load(path: Path) -> dict:
    with path.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


def test_moi_bang_silver_gold_deu_co_contract():
    names = {_load(p)["table"] for p in CONTRACTS}
    assert {"fs_extracted_raw", "fin_statement_long", "pipeline_runs", "fact_financial", "dim_date", "dim_account",
            "dim_chain"} <= names


@pytest.mark.parametrize("path", CONTRACTS, ids=lambda p: p.stem)
def test_schema_that_khop_contract(path):
    c = _load(path)
    table = ROOT / c["path"]
    if not DeltaTable.is_deltatable(str(table)):
        pytest.skip(f"chưa có bảng {c['path']}")
    df = pl.read_delta(str(table))
    want = {col["name"]: col["type"] for col in c["columns"]}
    got = {name: str(dtype) for name, dtype in df.schema.items()}
    assert got == want, {"thiếu": sorted(want.keys() - got.keys()), "thừa": sorted(got.keys() - want.keys()),
                         "khác kiểu": {k: (want[k], got[k]) for k in want.keys() & got.keys() if want[k] != got[k]}}
    nulls = {col["name"]: df[col["name"]].null_count() for col in c["columns"] if not col["nullable"]}
    assert not {k: v for k, v in nulls.items() if v}, "cột khai báo nullable: false có giá trị null"
    if c.get("key"):
        dup = df.group_by(c["key"]).len().filter(pl.col("len") > 1)
        assert dup.is_empty(), f"khóa {c['key']} trùng {dup.height} nhóm"
