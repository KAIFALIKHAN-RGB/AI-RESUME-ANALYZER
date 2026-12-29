import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from google.api_core import exceptions

from analyzer.jd_matcher import match_skills, jd_match
from analyzer.skill_matcher import unique_skills
from utils import gemini_analyzer as ga


def payload(**changes):
    return dict({
        "profession": "Developer",
        "resume_skills": ["Python", "JS", "JavaScript", "C++"],
        "jd_skills": ["python", "JavaScript", "C#", "Docker"],
        "missing_resume_skills": ["Docker", "PYTHON"],
        "strengths": ["Python experience"],
        "weaknesses": ["No Docker"],
        "feedback": "Practice Docker.",
    }, **changes)


def test_normalized_match_and_distinct_languages():
    assert unique_skills(["JS", "javascript", " C++ ", "C#", "C"]) == ["JS", "C++", "C#", "C"]
    matched, missing, score = match_skills(["JS", "C++"], ["JavaScript", "C#", "C++", "javascript"])
    assert matched == ["JavaScript", "C++"]
    assert missing == ["C#"]
    assert score == pytest.approx(100 * 2 / 3)


def test_legacy_keyword_boundary():
    assert jd_match("JavaScript", "Java required") == ([], ["java"], 0)


def test_score_calculated_in_python_not_model():
    extraction = ga.parse_extraction(json.dumps(payload()))
    result = ga.build_analysis(extraction, True)
    assert result["match_percentage"] == 50
    assert result["matched_skills"] == ["python", "JavaScript"]
    assert result["missing_skills"] == ["C#", "Docker"]
    assert len(result["resume_skills"]) == 3
    assert ga.build_analysis(extraction, True) == result


def test_resume_only_and_no_targets():
    result = ga.build_analysis(ga.parse_extraction(json.dumps(payload())), False)
    assert result["resume_score"] == 75
    assert result["missing_resume_skills"] == ["Docker"]
    assert result["match_percentage"] is None
    empty = ga.parse_extraction(json.dumps(payload(resume_skills=[], jd_skills=[], missing_resume_skills=[])))
    assert ga.build_analysis(empty, True)["match_percentage"] is None
    assert ga.build_analysis(empty, False)["resume_score"] is None


@pytest.mark.parametrize("raw", ["", "not json", "{}", "[]", json.dumps(payload(resume_skills="Python")),
                                  json.dumps(payload(feedback="")), json.dumps(payload(jd_skills=[123])),
                                  json.dumps(payload(match_percentage=999)), json.dumps(payload(resume_skills=[" "]))])
def test_invalid_response_is_explicit_error(raw):
    with pytest.raises(ga.AnalysisError):
        ga.parse_extraction(raw)


def test_fenced_json():
    assert ga.parse_extraction("```json\n" + json.dumps(payload()) + "\n```").profession == "Developer"


def test_retry_then_success(monkeypatch):
    model = Mock()
    model.generate_content.side_effect = [exceptions.ServiceUnavailable("busy"),
                                          SimpleNamespace(text=json.dumps(payload()))]
    sleep = Mock()
    monkeypatch.setattr(ga.time, "sleep", sleep)
    monkeypatch.setattr(ga, "_get_model", lambda: model)
    result = ga.analyze_resume("Python, JS, C++", "Python, JavaScript, C#, Docker")
    assert result["match_percentage"] == 50
    assert model.generate_content.call_count == 2
    assert model.generate_content.call_args.kwargs["request_options"] == {"timeout": 30, "retry": None}
    sleep.assert_called_once_with(1)


def test_retry_bounded(monkeypatch):
    model = Mock()
    model.generate_content.side_effect = exceptions.DeadlineExceeded("slow")
    monkeypatch.setattr(ga.time, "sleep", Mock())
    with pytest.raises(ga.AnalysisError, match="timed out"):
        ga._request(model, "prompt")
    assert model.generate_content.call_count == ga.MAX_ATTEMPTS


def test_non_retryable_error_not_repeated(monkeypatch):
    model = Mock()
    model.generate_content.side_effect = exceptions.PermissionDenied("private details")
    monkeypatch.setattr(ga.time, "sleep", Mock())
    with pytest.raises(ga.AnalysisError) as err:
        ga._request(model, "prompt")
    assert "private details" not in str(err.value)
    assert model.generate_content.call_count == 1


def test_invalid_input_avoids_api(monkeypatch):
    get_model = Mock()
    monkeypatch.setattr(ga, "_get_model", get_model)
    with pytest.raises(ValueError):
        ga.analyze_resume(" ")
    with pytest.raises(ga.AnalysisError):
        ga.analyze_resume("Python", "x" * 20001)
    get_model.assert_not_called()


def test_legacy_helpers_reuse_validated_workflow(monkeypatch):
    from utils import gemini_feedback, jd_analyzer

    analyze = Mock(return_value={"feedback": "Practice Docker."})
    monkeypatch.setattr(gemini_feedback, "analyze_resume", analyze)
    assert gemini_feedback.get_resume_feedback("resume", "jd") == "Practice Docker."
    analyze.assert_called_once_with("resume", "jd")
    monkeypatch.setattr(jd_analyzer, "_get_model", Mock())
    monkeypatch.setattr(jd_analyzer, "_request", lambda *args: '{"skills":["JS","JavaScript"]}')
    assert jd_analyzer.analyze_jd("JavaScript required") == {"skills": ["JS"]}
    monkeypatch.setattr(jd_analyzer, "_request", lambda *args: '{"skills":"wrong"}')
    with pytest.raises(ga.AnalysisError):
        jd_analyzer.analyze_jd("JavaScript required")


@pytest.mark.parametrize("target,expected", [
    ("AI Engineer", "role"), ("Senior Backend Developer", "role"),
    ("AI Engineer Intern", "role"), ("Data Scientist", "role"),
    ("AI Engineer: Python, Docker", "jd"),
    ("Python, SQL, Docker", "jd"), ("AI engineer with Python", "jd"),
    ("Python required", "jd"), ("", "resume"),
])
def test_target_mode(target, expected):
    assert ga.target_mode(target) == expected


def test_role_title_prompts_for_independent_suggested_skills(monkeypatch):
    model = Mock()
    model.generate_content.return_value = SimpleNamespace(text=json.dumps(payload(
        resume_skills=["Python", "FastAPI"], jd_skills=["Python", "FastAPI", "Docker", "SQL"])))
    monkeypatch.setattr(ga, "_get_model", lambda: model)
    result = ga.analyze_resume("Python and FastAPI", "AI Engineer")
    assert result["target_kind"] == "role"
    assert result["matched_skills"] == ["Python", "FastAPI"]
    assert result["missing_skills"] == ["Docker", "SQL"]
    assert result["match_percentage"] == 50
    assert "independently of the candidate" in model.generate_content.call_args.args[0]


def test_role_title_with_no_suggested_skills_is_retryable_error(monkeypatch):
    model = Mock()
    model.generate_content.return_value = SimpleNamespace(text=json.dumps(payload(jd_skills=[])))
    monkeypatch.setattr(ga, "_get_model", lambda: model)
    with pytest.raises(ga.AnalysisError, match="No role skills"):
        ga.analyze_resume("Python", "AI Engineer")


def test_full_jd_without_required_skills_stays_unscored(monkeypatch):
    model = Mock()
    model.generate_content.return_value = SimpleNamespace(text=json.dumps(payload(jd_skills=[])))
    monkeypatch.setattr(ga, "_get_model", lambda: model)
    result = ga.analyze_resume("Python", "We are looking for an AI Engineer.")
    assert result["target_kind"] == "jd"
    assert result["match_percentage"] is None
    assert "Do not invent requirements" in model.generate_content.call_args.args[0]


def test_directional_evidence_and_related_skills():
    from analyzer.jd_matcher import match_skill_evidence

    result = match_skill_evidence(
        ["Python", "RAG", "ChromaDB", "FastAPI", "REST APIs", "Gemini API", "Sentence Transformers"],
        ["Python", "Retrieval Augmented Generation", "Vector Databases", "APIs", "LLMs",
         "NLP", "Docker", "PyTorch", "vector db"],
    )
    assert result["exact_skills"] == ["Python", "Retrieval Augmented Generation"]
    assert result["covered_skills"] == {
        "Vector Databases": ["ChromaDB"], "APIs": ["FastAPI", "REST APIs"],
    }
    assert result["related_skills"] == {"LLMs": ["RAG", "Gemini API"],
                                        "NLP": ["RAG", "Sentence Transformers"]}
    assert result["missing_skills"] == ["Docker", "PyTorch"]
    assert result["match_percentage"] == 50


def test_broad_evidence_does_not_prove_specific_tool():
    from analyzer.jd_matcher import match_skill_evidence

    result = match_skill_evidence(["Vector Databases", "APIs", "LLMs"],
                                  ["ChromaDB", "FastAPI", "Gemini API"])
    assert result["missing_skills"] == ["ChromaDB", "FastAPI", "Gemini API"]
    assert result["match_percentage"] == 0


@pytest.mark.parametrize("role_only", [True, False])
def test_role_and_jd_use_same_evidence_rules(role_only):
    extraction = ga.parse_extraction(json.dumps(payload(
        resume_skills=["Python", "ChromaDB", "Gemini API"],
        jd_skills=["Python", "Vector Databases", "LLMs", "Docker"])))
    result = ga.build_analysis(extraction, True, role_only=role_only)
    assert result["matched_skills"] == ["Python", "Vector Databases"]
    assert result["related_skills"] == {"LLMs": ["Gemini API"]}
    assert result["missing_skills"] == ["Docker"]
    assert result["match_percentage"] == 50


def test_related_only_is_not_full_coverage():
    from analyzer.jd_matcher import match_skill_evidence

    result = match_skill_evidence(["RAG"], ["LLMs"])
    assert result["matched_skills"] == []
    assert result["missing_skills"] == []
    assert result["related_skills"] == {"LLMs": ["RAG"]}
    assert result["match_percentage"] == 0
    assert match_skills(["RAG"], ["LLMs"]) == ([], ["LLMs"], 0)


def test_ai_engineer_reported_false_negative_regression():
    # Reproduce the reported skill lists, not a live model response.
    resume = ["Python", "Java", "SQL", "C", "HTML", "CSS", "RAG", "Vector Embeddings",
              "Sentence Transformers", "ChromaDB", "Gemini API", "Prompt Engineering",
              "FastAPI", "Pydantic", "REST APIs", "Pytest", "JavaScript", "React.js",
              "Node.js", "Express.js", "Streamlit", "MySQL", "Git", "GitHub"]
    targets = ["RAG", "Python", "Machine Learning", "Deep Learning", "PyTorch",
               "TensorFlow", "Natural Language Processing", "Large Language Models",
               "Vector Databases", "LangChain", "MLOps", "APIs", "Docker", "Cloud Platforms"]
    extraction = ga.parse_extraction(json.dumps(payload(resume_skills=resume, jd_skills=targets)))
    result = ga.build_analysis(extraction, True, role_only=True)
    assert result["matched_skills"] == ["RAG", "Python", "Vector Databases", "APIs"]
    assert set(result["related_skills"]) == {
        "Machine Learning", "Deep Learning", "Natural Language Processing",
        "Large Language Models", "LangChain",
    }
    assert result["missing_skills"] == ["PyTorch", "TensorFlow", "MLOps", "Docker", "Cloud Platforms"]
    assert result["match_percentage"] == pytest.approx(400 / 14)
    assert len(result["matched_skills"]) + len(result["related_skills"]) + len(result["missing_skills"]) == len(targets)
