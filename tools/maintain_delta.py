"""Bảo trì bảng Delta: optimize (gộp file nhỏ) + vacuum (xóa file không còn được phiên bản nào trong 30 ngày tham chiếu).

    python tools/maintain_delta.py            # mọi bảng Silver/Gold
    python tools/maintain_delta.py --dry-run  # chỉ liệt kê file vacuum sẽ xóa, không gộp, không xóa

Ảnh hưởng tới time travel (ghi trong docs/huong_dan_ky_thuat.md): optimize tạo một phiên bản mới, số liệu không đổi. Vacuum xóa file dữ liệu
mà chỉ các phiên bản cũ hơn 30 ngày còn dùng: sau đó `pl.read_delta(path, version=v)` với v cũ hơn mốc đó báo lỗi
thiếu file, dù lịch sử thao tác (`DeltaTable.history()`) vẫn còn. Gold đã vacuum retention 0 sau mỗi lần dựng
(silver_to_gold), nên time travel chỉ dùng ở Silver.
"""
import sys
from pathlib import Path

from deltalake import DeltaTable

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.common.lock import run_locked  # noqa: E402
from src.common.paths import GOLD_DIR, SILVER_DIR  # noqa: E402

RETENTION_HOURS = 30 * 24
TABLES = [SILVER_DIR / "fs_extracted_raw", SILVER_DIR / "fin_statement_long", SILVER_DIR / "_meta" / "pipeline_runs",
          *(GOLD_DIR / t for t in ("fact_financial", "dim_date", "dim_account", "dim_chain"))]


def maintain(path: Path, dry_run: bool = False, retention_hours: int = RETENTION_HOURS) -> dict:
    """Gộp file nhỏ rồi vacuum một bảng. Trả {files_added, files_removed (optimize), vacuumed, version}."""
    dt = DeltaTable(str(path))
    out = {"files_added": 0, "files_removed": 0}
    if not dry_run:
        m = dt.optimize.compact()
        out.update(files_added=m.get("numFilesAdded", 0), files_removed=m.get("numFilesRemoved", 0))
        dt = DeltaTable(str(path))
    out["vacuumed"] = len(dt.vacuum(retention_hours=retention_hours, dry_run=dry_run, enforce_retention_duration=False))
    out["version"] = DeltaTable(str(path)).version()
    return out


def main(argv: list[str]) -> int:
    dry = "--dry-run" in argv
    for path in TABLES:
        if not DeltaTable.is_deltatable(str(path)):
            continue
        r = maintain(path, dry)
        print(f"[delta] {path.relative_to(ROOT)}: gộp {r['files_removed']} -> {r['files_added']} file, "
              f"{'sẽ xóa' if dry else 'đã xóa'} {r['vacuumed']} file cũ hơn {RETENTION_HOURS // 24} ngày, v{r['version']}")
    return 0


if __name__ == "__main__":
    sys.exit(run_locked(main, sys.argv[1:]))
