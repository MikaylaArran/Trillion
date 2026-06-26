"""
Thread-safe inbox for proactive notices from the heartbeat loop.
Notices accumulate here and are drained by the main loop on each iteration.
"""
import queue
import uuid
from typing import Literal


class Inbox:
    def __init__(self) -> None:
        self._q: queue.Queue[dict] = queue.Queue()
        self._dismissed: set[str] = set()

    def put(self, text: str, importance: Literal["low", "high"] = "low") -> str:
        item_id = uuid.uuid4().hex[:6]
        self._q.put({"id": item_id, "text": text, "importance": importance})
        return item_id

    def drain(self) -> list[dict]:
        items = []
        while True:
            try:
                item = self._q.get_nowait()
                if item["id"] not in self._dismissed:
                    items.append(item)
            except queue.Empty:
                break
        return items

    def dismiss(self, item_id: str) -> bool:
        self._dismissed.add(item_id)
        return True
