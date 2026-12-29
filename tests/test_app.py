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
    result.update(exact_skills=result["matched_skills"], covered_skills={}, related_skills={})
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
    assert metrics["Matched Skills"] == "6"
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


def test_role_title_result_is_labeled_as_estimate(monkeypatch):
    result = {
        "profession": "AI Engineer", "resume_skills": ["Python", "SQL"],
        "jd_skills": ["Python", "Docker"], "matched_skills": ["Python"],
        "missing_skills": ["Docker"], "missing_resume_skills": [],
        "resume_score": 100.0, "match_percentage": 50.0, "target_kind": "role",
        "strengths": ["Python"], "weaknesses": ["Docker"], "feedback": "Practice Docker.",
    }
    result.update(exact_skills=result["matched_skills"], covered_skills={}, related_skills={})
    analyze = Mock(return_value=result)
    monkeypatch.setattr(ga, "analyze_resume", analyze)
    app = AppTest.from_file("app.py").run()
    app.get("file_uploader")[0].upload("resume.docx", sample_resume()).run()
    app.text_area[0].set_value("AI Engineer").run()
    app.checkbox[0].check().run()
    app.button[0].click().run()
    assert not app.exception
    metrics = {item.label: item.value for item in app.metric}
    assert metrics["Est. Role Match"] == "50.00%"
    assert "JD Match" not in metrics
    assert "Resume Score" not in metrics
    assert metrics["Related Skills"] == "0"
    assert metrics["Matched Skills"] == "1"
    assert metrics["Missing Skills"] == "1"
    assert any("not employer-specific JD requirements" in item.value for item in app.caption)
    analyze.assert_called_once()


def test_no_jd_targets_does_not_report_no_resume_skills(monkeypatch):
    result = {
        "profession": "AI Engineer", "resume_skills": ["Python", "SQL"],
        "jd_skills": [], "matched_skills": [], "missing_skills": [],
        "missing_resume_skills": [], "resume_score": 100.0,
        "match_percentage": None, "target_kind": "jd", "strengths": [],
        "weaknesses": [], "feedback": "Paste a full JD.",
    }
    result.update(exact_skills=[], covered_skills={}, related_skills={})
    monkeypatch.setattr(ga, "analyze_resume", Mock(return_value=result))
    app = AppTest.from_file("app.py").run()
    app.get("file_uploader")[0].upload("resume.docx", sample_resume()).run()
    app.text_area[0].set_value("We are looking for an AI Engineer.").run()
    app.checkbox[0].check().run()
    app.button[0].click().run()
    assert not app.exception
    metrics = {item.label: item.value for item in app.metric}
    assert metrics["JD Match"] == "N/A"
    assert any("No target skills to compare" in item.value for item in app.info)
    assert not any(item.value == "No matching skills found." for item in app.info)


def test_evidence_dashboard_has_separate_counts(monkeypatch):
    extraction = ga.Extraction(
        profession="AI Engineer", resume_skills=["ChromaDB", "Gemini API", "Python"],
        jd_skills=["Vector Databases", "LLMs", "Python", "Docker"], missing_resume_skills=[],
        strengths=[], weaknesses=[], feedback="Practice Docker.",
    )
    result = ga.build_analysis(extraction, True, role_only=True)
    monkeypatch.setattr(ga, "analyze_resume", Mock(return_value=result))
    app = AppTest.from_file("app.py").run()
    app.get("file_uploader")[0].upload("resume.docx", sample_resume()).run()
    app.text_area[0].set_value("AI Engineer").run()
    app.checkbox[0].check().run()
    app.button[0].click().run()
    assert not app.exception
    assert {item.label: item.value for item in app.metric} == {
        "Est. Role Match": "50.00%", "Matched Skills": "2",
        "Related Skills": "1", "Missing Skills": "1",
    }
    assert any("Evidence-based matches" in item.value for item in app.markdown)
    assert any("Related skills (not counted)" in item.value for item in app.markdown)
