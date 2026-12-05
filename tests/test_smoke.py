"""Smoke tests: run with  python tests/test_smoke.py  (or pytest)."""
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "app.py")
PAGES = ["views/home.py", "views/recommend.py", "views/yield_pred.py", "views/insights.py", "views/performance.py",
         "views/batch.py", "views/weather_tips.py", "views/history.py", "views/about.py"]


def new(page="views/home.py"):
    at = AppTest.from_file(APP, default_timeout=180)
    at.run()
    if page != "views/home.py":
        at.switch_page(page).run()
    return at


def test_every_page_loads():
    for p in PAGES:
        at = new(p)
        assert not at.exception, (p, [e.value for e in at.exception])
        print("ok  ", p)


def test_recommend_flow():
    at = new("views/recommend.py")
    next(b for b in at.button if b.key == "btn_recommend").click().run()
    assert not at.exception, [e.value for e in at.exception]
    assert "rec_result" in at.session_state
    print("ok   recommend:", at.session_state["rec_result"]["res"][0]["name"])


def test_yield_flow():
    at = new("views/yield_pred.py")
    next(b for b in at.button if b.key == "btn_yield").click().run()
    assert not at.exception, [e.value for e in at.exception]
    assert "yield_result" in at.session_state
    print("ok   yield:", at.session_state["yield_result"]["res"]["yield_t_ha"])


def test_dark_and_hindi():
    at = new("views/recommend.py")
    at.session_state["dark"] = True
    at.session_state["lang"] = "hi"
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    print("ok   dark + hindi")


if __name__ == "__main__":
    test_every_page_loads(); test_recommend_flow(); test_yield_flow(); test_dark_and_hindi()
    print("ALL PASSED")
