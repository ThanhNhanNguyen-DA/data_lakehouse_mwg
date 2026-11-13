"""Chạy toàn bộ pipeline: crawl mwg.vn (incremental) -> bóc tách + DQ -> Silver -> Gold.

    python run_pipeline.py                  # incremental: crawl, chỉ chạy tiếp khi có tài liệu mới
    python run_pipeline.py --backfill       # lần đầu: crawl toàn bộ lịch sử
    python run_pipeline.py --force          # chạy lại bóc tách/Silver/Gold từ Bronze sẵn có, KHÔNG gọi mwg.vn
    python run_pipeline.py --force --crawl  # crawl rồi chạy lại toàn bộ (GitHub Actions khi chọn force)
    python run_pipeline.py --no-crawl       # bỏ bước crawl (máy offline), dùng Bronze sẵn có

Chỉ khi crawl mới gọi mạng (kể cả tải lại file Bronze thiếu theo manifest, kiểm sha256). Không crawl mà thiếu file
Bronze thì dừng.

Khóa chống chạy đồng thời: data/_state/pipeline.lock (PID + thời điểm). Lượt sau thấy khóa của tiến trình còn sống
thì dừng (mã 2); khóa của PID đã chết thì gỡ rồi chạy. Hai lượt chồng nhau từng ghi đè Silver/Gold (DBG-41).

Bóc tách dùng cache OCR (data/_cache/ocr), nên chạy lại không OCR lại file cũ. Sửa config/manual_overrides.csv
(xác nhận ô pending) thì chạy với --force để áp dụng.
"""
from __future__ import annotations

import sys
import time
import uuid
from datetime import datetime

from src.common.lock import LOCK, PipelineLocked, acquire_lock, release_lock  # noqa: F401 (LOCK: test thay thế)
from src.common import run_log
from src.extraction import run_extraction
from src.ingestion import mwg_crawler
from src.transform import bronze_to_silver, silver_to_gold

def main(argv: list[str]) -> int:
    try:
        acquire_lock()
    except PipelineLocked as e:
        print(f"[pipeline] Dừng: {e}")
        return 2
    try:
        return _run(argv)
    finally:
        release_lock()


def _run(argv: list[str]) -> int:
    """Một lượt pipeline; luôn ghi một dòng vào data/silver/_meta/pipeline_runs (kể cả khi lỗi)."""
    log = {"run_id": uuid.uuid4().hex, "started_at": datetime.now(), "status": "failed"}
    try:
        code = _steps(argv, log)
        return code
    except Exception as e:
        log["message"] = f"{type(e).__name__}: {e}"[:500]
        raise
    finally:
        try:
            log.update(finished_at=datetime.now(), **run_log.table_stats())
            run_log.record_run(log)
        except Exception as e:  # nhật ký hỏng không được che lỗi thật của lượt chạy
            print(f"[pipeline] Không ghi được pipeline_runs: {e}")


def _steps(argv: list[str], log: dict) -> int:
    t0 = time.time()
    force = "--force" in argv
    # --force chỉ dựng lại từ Bronze sẵn có; muốn crawl kèm thì thêm --crawl
    crawl = "--no-crawl" not in argv and ("--crawl" in argv or "--backfill" in argv or not force)
    log["mode"] = ("backfill" if "--backfill" in argv else "force" if force else "incremental") + ("+crawl" if crawl else "")
    new = []
    if crawl:
        new = mwg_crawler.crawl(backfill="--backfill" in argv)
        print(f"[pipeline] Crawl: {len(new)} tài liệu mới")
    log["new_docs"] = len(new)
    if not new and not force:
        print("[pipeline] Không có tài liệu mới. Dùng --force để chạy lại bóc tách, Silver, Gold.")
        log["status"] = "no_new_docs"
        return 0
    # repo không chứa PDF Bronze (clone mới, runner CI): tải lại theo manifest trước khi bóc tách. Thiếu file mà vẫn
    # chạy thì báo cáo đó biến mất khỏi Silver/Gold -> dừng thay vì ghi đè bằng dữ liệu thiếu.
    if mwg_crawler.missing_files().height and crawl:  # tải lại cũng là gọi mạng: chỉ khi được crawl
        mwg_crawler.restore_missing()
    still = mwg_crawler.missing_files()
    if still.height:
        print(f"[pipeline] Thiếu {still.height} file Bronze (vd. {still['path'][0]}); không chạy bóc tách. "
              "Chạy: python -m src.ingestion.mwg_crawler --restore, hoặc thêm --crawl")
        log.update(status="missing_bronze", message=f"thiếu {still.height} file Bronze")
        return 1
    summary = run_extraction.run() or {}
    log.update({k: summary.get(k) for k in ("critical_b01", "critical_b02", "critical_b03")})
    bronze_to_silver.run()
    silver_to_gold.run()
    print(f"[pipeline] Xong sau {time.time() - t0:.0f} giây")
    log["status"] = "success"
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
