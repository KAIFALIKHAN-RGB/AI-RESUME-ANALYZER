"""Normalize skill names without conflating related but distinct skills."""
import re
import unicodedata

from analyzer.skills_list import SKILLS

ALIASES = {
    "js": "javascript", "java script": "javascript",
    "ts": "typescript", "type script": "typescript",
    "react.js": "react", "reactjs": "react", "react js": "react",
    "nodejs": "node.js", "node js": "node.js",
    "postgres": "postgresql", "ms sql": "sql server",
    "microsoft sql server": "sql server",
    "py": "python", "python 3": "python", "python3": "python",
    "c sharp": "c#", "c plus plus": "c++",
    "dotnet": ".net", "dot net": ".net",
    "ml": "machine learning", "dl": "deep learning",
    "rag": "retrieval-augmented generation",
    "retrieval augmented generation": "retrieval-augmented generation",
    "llm": "large language models", "llms": "large language models",
    "large language model": "large language models",
    "nlp": "natural language processing",
    "vector db": "vector databases", "vector dbs": "vector databases",
    "vector database": "vector databases",
    "api": "apis", "rest api": "rest apis",
    "google gemini api": "gemini api",
    "restful api": "rest apis", "restful apis": "rest apis",
}


def skill_key(value):
    key = " ".join(unicodedata.normalize("NFKC", value).casefold().split())
    return ALIASES.get(key, key)


def unique_skills(skills):
    """Return the first display spelling for each canonical skill."""
    unique = {}
    for skill in skills:
        display = " ".join(skill.split())
        if display:
            unique.setdefault(skill_key(display), display)
    return list(unique.values())


def analyze_skills(text):
    """Legacy keyword helper; use boundaries instead of substring matching."""
    text = unicodedata.normalize("NFKC", text).casefold()
    found = [skill for skill in SKILLS
             if re.search(r"(?<![\w+#])" + re.escape(skill) + r"(?![\w+#])", text)]
    missing = [skill for skill in SKILLS if skill not in found]
    return found, missing, SKILLS
