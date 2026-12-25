import os
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from textsys.pipeline import Pipeline

_pipeline = None


def process_one(path_str):
    """Serve ONE request in a worker process. Returns a plain dict (easy to pickle)."""
    global _pipeline
    if _pipeline is None:
        _pipeline = Pipeline(steps=["gray"])
    result = _pipeline.process(Path(path_str))
    row = result.to_row()
    row["path"] = path_str
    row["text"] = result.text
    row["top_words"] = result.stats.top_words if result.stats else []
    row["stats"] = result.stats.to_dict() if result.stats else {}
    row["worker"] = os.getpid()
    return row


def run_parallel(paths, n_workers, on_result):
    """Serve all requests on n_workers processes; call on_result(row) for each finished one."""
    os.environ["OMP_THREAD_LIMIT"] = "1"
    start = time.perf_counter()
    with ProcessPoolExecutor(max_workers=n_workers) as pool:
        futures = {pool.submit(process_one, str(p)): str(p) for p in paths}
        for future in as_completed(futures):
            path_str = futures[future]
            try:
                row = future.result()
            except Exception as e:
                row = {"path": path_str, "file": Path(path_str).name, "status": "error",
                       "words": 0, "language": "", "confidence": 0.0, "t_total": 0.0,
                       "error": f"{type(e).__name__}: {e}", "text": "", "top_words": [],
                       "stats": {}, "worker": None}
            on_result(row)
    return time.perf_counter() - start
