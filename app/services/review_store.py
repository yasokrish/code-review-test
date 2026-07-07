"""In-memory store for async AI-enhanced review results (real-time mode)."""

from threading import Lock

from app.models.review import ReviewResult

_lock = Lock()
_status: dict[str, str] = {}
_results: dict[str, ReviewResult] = {}


def review_key(owner: str, repository: str, pr_number: int) -> str:
    return f"{owner}/{repository}/{pr_number}"


def set_status(key: str, status: str) -> None:
    with _lock:
        _status[key] = status


def set_result(key: str, result: ReviewResult, status: str = "complete") -> None:
    with _lock:
        _results[key] = result
        _status[key] = status


def get_snapshot(key: str) -> tuple[str | None, ReviewResult | None]:
    with _lock:
        return _status.get(key), _results.get(key)


def clear_key(key: str) -> None:
    with _lock:
        _status.pop(key, None)
        _results.pop(key, None)
