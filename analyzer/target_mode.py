"""Distinguish short job titles from descriptions containing requirements."""
import re

# Conservative title detection: skill lists and sentences are not role titles.
_ROLE_NOUN = re.compile(
    r"\b(engineer|developer|scientist|analyst|architect|researcher|"
    r"designer|manager|consultant|specialist|administrator|technician|"
    r"associate|intern|trainee|lead|officer|accountant|teacher|recruiter)\b",
    re.IGNORECASE,
)
_REQUIREMENTS = re.compile(
    r"\b(required|requirements?|skills?|experience|must|preferred|proficiency|"
    r"proficient|responsibilities|qualifications|looking|seeking|knowledge|"
    r"needs?|with|should|years?)\b",
    re.IGNORECASE,
)


def target_mode(text):
    """Return 'resume', 'role', or 'jd' without guessing JD requirements."""
    text = (text or "").strip()
    if not text:
        return "resume"
    if (
        len(text) <= 100
        and len(text.split()) <= 9
        and not re.search(r"[,;:\n\r.!?]", text)
        and _ROLE_NOUN.search(text)
        and not _REQUIREMENTS.search(text)
    ):
        return "role"
    return "jd"
