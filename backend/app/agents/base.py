from datetime import datetime, timezone
from typing import Any, Dict, List


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def sanitize_str_list(values: Any, limit: int = 12) -> List[str]:
    if not isinstance(values, list):
        return []
    cleaned: List[str] = []
    for item in values[:limit]:
        s = str(item).strip()
        if s and s not in cleaned:
            cleaned.append(s[:120])
    return cleaned


def make_agent_log(
    log_id: str,
    agent_name: str,
    report_id: str,
    action: str,
    result: Dict[str, Any],
    execution_status: str = "completed",
) -> Dict[str, Any]:
    return {
        "log_id": log_id,
        "agent_name": agent_name,
        "report_id": report_id,
        "action": action,
        "result": result,
        "execution_status": execution_status,
        "timestamp": utc_now_iso(),
        "created_at": utc_now_iso(),
    }
