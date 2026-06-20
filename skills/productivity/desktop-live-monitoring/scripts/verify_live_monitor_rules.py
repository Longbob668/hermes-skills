"""Deterministic verification for tk-live live_monitor_watcher.py rules.

Run from any cwd on the Windows host:
  python scripts/verify_live_monitor_rules.py

This checks class-level monitoring invariants without sending webhooks or capturing the screen:
- normal cadence is 3 minutes
- warning and black/capture-failed retry cadence is 1 minute
- warning detection triggers on any 2 of 3 cues
- Feishu/Hermes control-chat text and chat timestamps are ignored
- black/capture-failed Feishu flag appears only after 3 consecutive failures
"""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
import sys
import tempfile
import types
from pathlib import Path

WATCHER = Path.home() / "AppData/Local/hermes/profiles/tk-live/live_monitor_watcher.py"


def load_watcher():
    source = WATCHER.read_text(encoding="utf-8")
    compile(source, str(WATCHER), "exec")

    fake_mod = types.ModuleType("rapidocr_onnxruntime")

    class FakeRapidOCR:
        def __call__(self, img):
            return [], 0.0

    fake_mod.RapidOCR = FakeRapidOCR
    sys.modules["rapidocr_onnxruntime"] = fake_mod

    spec = importlib.util.spec_from_file_location("watcher_under_test", WATCHER)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class OCRStub:
    def __init__(self, texts):
        self.texts = texts

    def __call__(self, img):
        return [[None, text, 0.99] for text in self.texts], 0.01


def main() -> int:
    w = load_watcher()

    def check(texts):
        w.OCR = OCRStub(texts)
        return w.detect_warning(object())

    assert check(["无活动", "关闭直播警告"])[0] is True
    assert check(["关闭直播警告", "04:44"])[0] is True
    assert check(["无活动", "04:44"])[0] is True
    assert check(["关闭直播警告"])[0] is False
    assert check(["04:44"])[0] is False
    assert check(["无活动", "关闭直播警告", "TK-Liver直播监督员", "更新技能要求", "23:41"])[0] is False
    assert check(["关闭直播警告", "23:41"])[0] is False
    assert check(["关闭直播警告", "04:44"])[1]["countdown"] == "04:44"

    tmp = tempfile.mkdtemp()
    try:
        w.STATE_PATH = os.path.join(tmp, "state.json")
        w.FEISHU_BLACKSCREEN_FLAG = os.path.join(tmp, "feishu_blackscreen.flag")
        w.LOG_PATH = os.path.join(tmp, "watcher.log")
        state = w.default_state()
        for i in range(1, 3):
            w.record_screen_failure(state, f"2026-06-20T00:00:0{i}", "test_failure")
            assert not os.path.exists(w.FEISHU_BLACKSCREEN_FLAG)
        w.record_screen_failure(state, "2026-06-20T00:00:03", "test_failure")
        assert os.path.exists(w.FEISHU_BLACKSCREEN_FLAG)
        payload = json.load(open(w.FEISHU_BLACKSCREEN_FLAG, encoding="utf-8"))
        assert payload["message"] == "黑屏了，截不到图。"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    assert w.NORMAL_INTERVAL == 180
    assert w.WARNING_INTERVAL == 60
    assert w.SCREEN_FAILURE_RETRY_INTERVAL == 60
    print("OK: live monitor rules verified")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
