from __future__ import annotations

import base64
import json

from kanbusclock.adapters.pixoo import PixooDevice


class _Response:
    def __init__(self, payload: dict):
        self._payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self._payload


def test_push_buffer_uses_base64_picdata(monkeypatch):
    captured: dict = {}

    def _fake_post(_url, body, timeout):
        payload = json.loads(body)
        captured["payload"] = payload
        if payload.get("Command") == "Draw/GetHttpGifId":
            return _Response({"error_code": 0, "PicId": 7})
        return _Response({"error_code": 0})

    device = PixooDevice("192.168.0.23")
    monkeypatch.setattr(device._session, "post", _fake_post)
    assert device.connect() is True

    frame = [0, 255, 128, 64, 32, 16]
    device.push_buffer(frame)

    payload = captured["payload"]
    assert payload["Command"] == "Draw/SendHttpGif"
    assert payload["PicData"] == base64.b64encode(bytearray(frame)).decode()
    assert payload["PicID"] == 8
