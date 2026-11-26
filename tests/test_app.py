"""Smoke test: run the Streamlit script headless and exercise the assistant and simulator."""
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "app" / "streamlit_app.py")


def test_app_runs():
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception, at.exception
    assert len(at.tabs) == 5
    at.chat_input[0].set_value("Which product should we invest in and how much?").run()
    assert not at.exception, at.exception
    assert any("Lenses" in m.markdown[0].value for m in at.chat_message if m.markdown)
    at.slider[1].set_value(80_000).run()   # first product budget slider
    assert not at.exception, at.exception
    at.radio[0].set_value("Conservative").run()
    assert not at.exception, at.exception


if __name__ == "__main__":
    test_app_runs()
    print("Streamlit app smoke test passed")
