"""Compatibility helper using the validated resume analysis workflow."""
from utils.gemini_analyzer import analyze_resume


def get_resume_feedback(resume_text, jd_text):
    return analyze_resume(resume_text, jd_text)["feedback"]
