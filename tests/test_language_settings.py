import io
import json
from types import SimpleNamespace
from unittest.mock import Mock

import app
import i18n
import radio
import voice


def test_language_setting_is_opt_in_and_survives_restart(monkeypatch, tmp_path):
    monkeypatch.setattr(radio, "CONFIG", tmp_path / "config.json")
    monkeypatch.setattr(app, "system_lang", lambda: "en")
    monkeypatch.setattr(app, "Radio", lambda *args: SimpleNamespace(cfg=radio.load_config()))
    monkeypatch.setattr(app, "Voice", lambda: Mock())
    previous = i18n.LANG
    try:
        state = app.State()
        assert i18n.LANG == "en" and voice.current_id() == "lj"
        state.radio.cfg["volume"] = 0.8
        handler_type = app.make_handler(state)
        handler = handler_type.__new__(handler_type)
        handler.path = "/api/lang"
        handler.send_response = Mock()
        handler.end_headers = Mock()
        handler.send_error = Mock()

        def select(code):
            data = json.dumps({"lang": code}).encode()
            handler.headers = {"Content-Length": str(len(data))}
            handler.rfile = io.BytesIO(data)
            handler.do_POST()

        select("zh-CN")
        handler.send_response.assert_called_with(204)
        assert radio.load_config() == {"lang": "zh", "volume": 0.8}
        assert i18n.LANG == "zh" and voice.current_id() == voice.CHAO
        state.voice.flush.assert_called_once()
        app.State()
        assert i18n.LANG == "zh"

        select("en")
        assert radio.load_config()["lang"] == "en"
        app.State()
        assert i18n.LANG == "en"

        select("invalid-language")
        handler.send_error.assert_called_once_with(400)
        assert radio.load_config()["lang"] == "en"
        assert i18n.LANG == "en"
    finally:
        i18n.set_lang(previous)
