from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def run_app(tmp_path, monkeypatch):
    monkeypatch.setenv("DDQ_STATE_DIR", str(tmp_path))
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception
    at.button(key="run").click().run()
    assert not at.exception
    return at


def test_app_drafts_the_whole_questionnaire(tmp_path, monkeypatch):
    at = run_app(tmp_path, monkeypatch)
    labels = [m.label for m in at.metric]
    assert "Questions" in labels
    assert next(m.value for m in at.metric if m.label == "Questions") == "30"


def test_accepting_a_draft_records_it_and_enables_export(tmp_path, monkeypatch):
    at = run_app(tmp_path, monkeypatch)
    at.radio(key="flt").set_value("Ready").run()
    at.button(key="accept").click().run()
    assert not at.exception
    assert next(m.value for m in at.metric if m.label == "Approved by a reviewer") == "1"
    assert (tmp_path / "review_log.jsonl").exists()
    downloads = at.get("download_button")
    assert downloads and not downloads[0].proto.disabled
