from __future__ import annotations

from typing import Protocol

from kanbusclock.core.buffer import Buffer


class FrameSink(Protocol):
    def push(self, frame: Buffer) -> None: ...
    async def push_async(self, frame: Buffer) -> None: ...
    def reconnect(self) -> None: ...
