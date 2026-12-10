import json
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from typing import Any

from ska.config import get_settings

_lock = Lock()


def audit_log(
    *,
    team: str,
    route: str,
    query: str | None,
    outcome: str,
    key_fingerprint: str = "",
    extra: dict[str, Any] | None = None,
) -> None:
    settings = get_settings()
    path = Path(settings.audit_log_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    from ska.util import key_fingerprint as kfp

    q_hash = kfp(query) if query else ""
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "team": team,
        "route": route,
        "query_hash": q_hash,
        "key_fingerprint": key_fingerprint,
        "outcome": outcome,
    }
    if extra:
        record.update(extra)

    line = json.dumps(record, ensure_ascii=False)
    with _lock:
        with path.open("a", encoding="utf-8") as f:
            f.write(line + "\n")