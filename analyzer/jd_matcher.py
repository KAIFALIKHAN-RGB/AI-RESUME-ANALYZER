"""Compare extracted skills with deterministic, directional evidence rules."""
from analyzer.skill_matcher import analyze_skills, skill_key, unique_skills
from analyzer.scorer import calculate_score

# Specific evidence can cover a broader requirement, never the reverse.
COVERS = {
    "vector databases": ("ChromaDB", "Pinecone", "Qdrant", "Weaviate", "Milvus", "pgvector"),
    "apis": ("REST APIs", "FastAPI", "GraphQL", "API development"),
    "rest apis": ("FastAPI", "REST API development"),
}

# Related experience indicates a learning starting point, not full coverage.
RELATED = {
    "large language models": ("Gemini API", "OpenAI API", "RAG", "LangChain", "Prompt Engineering"),
    "natural language processing": ("Sentence Transformers", "Vector Embeddings", "RAG"),
    "machine learning": ("Sentence Transformers", "PyTorch", "TensorFlow", "scikit-learn"),
    "deep learning": ("PyTorch", "TensorFlow", "Sentence Transformers"),
    "mlops": ("Docker", "Kubernetes", "MLflow"),
    "cloud platforms": ("Docker", "Kubernetes"),
    "langchain": ("RAG",),
}


def match_skill_evidence(resume_skills, target_skills):
    """Classify each unique target once; related evidence earns no score credit."""
    present = {skill_key(item): item for item in unique_skills(resume_skills)}
    targets = unique_skills(target_skills)
    exact, covered, related, missing, matched = [], {}, {}, [], []

    def sources(rules, key):
        keys = {skill_key(item) for item in rules.get(key, ())}
        return [display for k, display in present.items() if k in keys]

    for target in targets:
        key = skill_key(target)
        if key in present:
            exact.append(target)
            matched.append(target)
        elif evidence := sources(COVERS, key):
            covered[target] = evidence
            matched.append(target)
        elif evidence := sources(RELATED, key):
            related[target] = evidence
        else:
            missing.append(target)
    return {
        "matched_skills": matched,
        "exact_skills": exact,
        "covered_skills": covered,
        "related_skills": related,
        "missing_skills": missing,
        "match_percentage": calculate_score(matched, len(targets)),
    }


def match_skills(resume_skills, target_skills):
    """Legacy tuple: related but unscored targets remain unmatched."""
    result = match_skill_evidence(resume_skills, target_skills)
    matched_keys = {skill_key(item) for item in result["matched_skills"]}
    unmatched = [item for item in unique_skills(target_skills) if skill_key(item) not in matched_keys]
    return result["matched_skills"], unmatched, result["match_percentage"]


def jd_match(resume_text, jd_text):
    """Legacy keyword interface; main app uses extracted skill lists."""
    return match_skills(analyze_skills(resume_text)[0], analyze_skills(jd_text)[0])
