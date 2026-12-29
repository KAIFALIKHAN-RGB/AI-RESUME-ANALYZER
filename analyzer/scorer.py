"""Deterministic skill coverage; not an ATS or hiring probability score."""
from analyzer.skill_matcher import unique_skills


def calculate_score(found_skills, total_skills):
    """Return 0–100 coverage, or None when no target skills exist."""
    if total_skills <= 0:
        return None
    return min(100.0, len(unique_skills(found_skills)) / total_skills * 100)
