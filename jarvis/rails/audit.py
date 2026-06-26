"""
Append-only audit log. Records every tool call with timestamp and result summary.
"""
import json
from datetime import datetime, timezone
from pathlib import Path

LOG_PATH = Path(__file__).parent.parent / "audit.log"


def log_tool_call(
    tool_name: str,
    inputs: dict,
    result: str,
    confirmed_by_user: bool = False,
) -> None:
    entry = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "tool": tool_name,
        "inputs": inputs,
        "result_summary": result[:200],
        "confirmed_by_user": confirmed_by_user,
    }
    with LOG_PATH.open("a") as f:
        f.write(json.dumps(entry) + "\n")
