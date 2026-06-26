from typing import TypedDict, Literal


class Turn(TypedDict):
    role: Literal["user", "assistant"]
    content: str | list


class History:
    def __init__(self) -> None:
        self._turns: list[Turn] = []

    def add_user(self, text: str) -> None:
        self._turns.append({"role": "user", "content": text})

    def add_assistant(self, text: str) -> None:
        self._turns.append({"role": "assistant", "content": text})

    def add_raw(self, turn: Turn) -> None:
        self._turns.append(turn)

    def as_list(self) -> list[Turn]:
        return list(self._turns)

    def clear(self) -> None:
        self._turns.clear()
