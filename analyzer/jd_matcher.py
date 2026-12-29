"""Compare normalized, extracted skills using deterministic Python logic."""
from analyzer.skill_matcher import analyze_skills, skill_key, unique_skills
from analyzer.scorer import calculate_score


def match_skills(resume_skills, target_skills):
    present = {skill_key(item) for item in resume_skills}
    target = unique_skills(target_skills)
    matched = [item for item in target if skill_key(item) in present]
    missing = [item for item in target if skill_key(item) not in present]
    return matched, missing, calculate_score(matched, len(target))


def jd_match(resume_text, jd_text):
    """Legacy keyword interface; main app uses extracted skill lists."""
    return match_skills(analyze_skills(resume_text)[0], analyze_skills(jd_text)[0])
