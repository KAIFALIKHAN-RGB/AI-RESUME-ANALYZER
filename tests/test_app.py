from io import BytesIO
from unittest.mock import Mock

import docx
from streamlit.testing.v1 import AppTest

from utils import gemini_analyzer as ga


def sample_resume():
    doc = docx.Document()
    doc.add_paragraph("Python, SQL, Docker")
    stream = BytesIO()
    doc.save(stream)
    return stream.getvalue()


def test_upload_consent_counts_and_reruns(monkeypatch):
    skills = ["Python", "SQL", "Docker", "Java", "Rust", "Go"]
    result = {
        "profession": "Developer", "resume_skills": skills,
        "jd_skills": skills + ["Kubernetes"], "matched_skills": skills,
        "missing_skills": ["Kubernetes"], "missing_resume_skills": [],
        "resume_score": 100.0, "match_percentage": 600 / 7,
        "strengths": ["Skills"], "weaknesses": ["Gap"], "feedback": "Practice.",
    }
    analyze = Mock(return_value=result)
    monkeypatch.setattr(ga, "analyze_resume", analyze)
    app = AppTest.from_file("app.py").run()
    assert not app.exception
    app.get("file_uploader")[0].upload("resume.docx", sample_resume()).run()
    assert app.button[0].disabled
    analyze.assert_not_called()
    app.text_area[0].set_value("Required: listed skills and Kubernetes").run()
    app.checkbox[0].check().run()
    assert not app.button[0].disabled
    analyze.assert_not_called()
    app.button[0].click().run()
    assert not app.exception
    assert not app.error or all(item.value == "Kubernetes" for item in app.error)
    metrics = {item.label: item.value for item in app.metric}
    assert metrics["Found Skills"] == "6"
    assert metrics["Missing Skills"] == "1"
    assert analyze.call_count == 1
    app.run()
    app.button[0].click().run()
    assert analyze.call_count == 1
    app.text_area[0].set_value("Different job").run()
    assert not app.metric
    assert analyze.call_count == 1
    app.checkbox[0].uncheck().run()
    assert app.button[0].disabled
    assert not app.metric
    assert not app.exception
