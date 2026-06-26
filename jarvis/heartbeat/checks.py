"""
Individual heartbeat check functions.
Each returns a string notice (or None if nothing to surface).
"""
from datetime import datetime


def daily_greeting() -> str | None:
    now = datetime.now()
    if 6 <= now.hour < 9:
        return f"Good morning! Today is {now.strftime('%A, %B %d')}."
    return None
