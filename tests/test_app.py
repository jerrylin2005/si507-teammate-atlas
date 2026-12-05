"""Exercise all three user modes and an era change in Streamlit's app harness."""

from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_three_modes_survive_user_interactions():
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=30)
    app.session_state["photos"] = False  # Interface tests must not depend on remote images.
    app.run()
    assert not app.exception
    assert len(app.tabs) == 3
    assert any(metric.label == "PTS" for metric in app.metric)
    assert any("Career teams & five-stat averages" == item.label for item in app.expander)
    assert any("Stephen Curry" == item.proto.popover.label for item in app.get("popover"))
    app.selectbox(key="career_rank").set_value("201145").run()  # Jeff Green
    assert any(metric.label == "CAREER TEAMMATE RANK · IN DATASET" and metric.value == "#1"
               for metric in app.metric)
    app.selectbox(key="start").set_value("201939")
    app.selectbox(key="end").set_value("201939").run()
    assert not app.exception
    assert any("zero steps" in message.value for message in app.success)
    app.selectbox(key="profile").set_value("977").run()
    app.text_input[0].set_value("zzzz-no-such-player").run()
    assert any("No teammates match" in message.value for message in app.info)
    app.select_slider[0].set_value(10).run()
    assert not app.exception
    app.slider(key="era").set_value((1997, 1997)).run()
    assert not app.exception
    assert app.selectbox(key="start").value != "201939"
    assert app.selectbox(key="career_rank").value == "201145"
    assert any(metric.label == "CAREER TEAMMATE RANK · IN DATASET" and metric.value == "#1"
               for metric in app.metric)
