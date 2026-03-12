from __future__ import annotations

import base64
import json
from typing import Any

import requests


class PixooDevice:
    """Minimal Pixoo HTTP adapter for KanbusClock."""

    def __init__(self, ip_address: str):
        self.ip_address = ip_address
        self._url = f"http://{ip_address}/post"
        self._session = requests.Session()
        self.last_error: str | None = None
        self._counter = 0

    def connect(self) -> bool:
        try:
            data = self._post_command({"Command": "Draw/GetHttpGifId"})
            self._counter = int(data.get("PicId", 0))
            self.last_error = None
            return isinstance(data, dict)
        except Exception as exc:
            self.last_error = f"{type(exc).__name__}: {exc}"
            return False

    def close(self) -> None:
        self._session.close()

    def push_buffer(self, data: list[int]) -> None:
        self._counter += 1
        raw = base64.b64encode(bytearray(data)).decode()
        payload = {
            "Command": "Draw/SendHttpGif",
            "PicNum": 1,
            "PicWidth": 64,
            "PicOffset": 0,
            "PicID": self._counter,
            "PicSpeed": 500,
            "PicData": raw,
        }
        self._post_command(payload)

    def set_screen_rotation(self, mode: int) -> None:
        self._post_command({"Command": "Device/SetScreenRotationAngle", "Mode": int(mode)})

    def _post_command(self, payload: dict[str, Any]) -> dict[str, Any]:
        response = self._session.post(self._url, json.dumps(payload), timeout=5)
        response.raise_for_status()
        data = response.json()
        if int(data.get("error_code", 0)) != 0:
            raise RuntimeError(f"Command failed: {data}")
        return data
