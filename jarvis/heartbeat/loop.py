"""
Background heartbeat loop. Runs as a daemon thread.
Reads check configuration from config.yaml and fires checks on their intervals.
"""
import threading
import time
from datetime import datetime

from jarvis.heartbeat.inbox import Inbox


def _is_quiet_hour(start: str, end: str) -> bool:
    now = datetime.now().strftime("%H:%M")
    # Simple string comparison works for "HH:MM" if start > end means overnight
    if start <= end:
        return start <= now < end
    else:  # overnight window e.g. 22:00–08:00
        return now >= start or now < end


def _load_config() -> dict:
    try:
        import yaml
        with open("config.yaml") as f:
            return yaml.safe_load(f) or {}
    except Exception:
        return {}


def _run_loop(inbox: Inbox) -> None:
    from jarvis.heartbeat import checks as check_module

    last_run: dict[str, float] = {}

    while True:
        cfg = _load_config()
        if cfg.get("heartbeat_paused"):
            time.sleep(10)
            continue

        quiet_cfg = cfg.get("quiet_hours", {})
        quiet_start = quiet_cfg.get("start", "22:00")
        quiet_end = quiet_cfg.get("end", "08:00")
        in_quiet = _is_quiet_hour(quiet_start, quiet_end)

        for check_cfg in cfg.get("heartbeat_checks", []):
            name = check_cfg.get("name", "")
            fn_name = check_cfg.get("fn", name)
            interval = int(check_cfg.get("interval_seconds", 3600))
            importance = check_cfg.get("importance", "low")

            now = time.time()
            if now - last_run.get(name, 0) < interval:
                continue

            fn = getattr(check_module, fn_name, None)
            if fn is None:
                continue

            last_run[name] = now
            try:
                result = fn()
                if result:
                    if importance == "low" and in_quiet:
                        # Hold until quiet hours end — re-queue and skip for now
                        # Simple approach: just don't surface yet, check will re-run
                        last_run[name] = now - interval + 300  # retry in 5 min
                        continue
                    inbox.put(result, importance=importance)
            except Exception:
                pass  # checks must never crash the loop

        time.sleep(5)


def start(inbox: Inbox) -> None:
    t = threading.Thread(target=_run_loop, args=(inbox,), daemon=True)
    t.start()
