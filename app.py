from html import escape
from pathlib import Path

import streamlit as st
from resume.pdf_reader import extract_pdf_text
from resume.docx_reader import extract_docx_text
from utils.gemini_analyzer import analyze_resume, AnalysisError
from resume.validation import validated_upload, MAX_FILE_BYTES, MAX_JD_CHARS
from utils.session_analysis import input_key, sync_result, analyze_once



st.set_page_config(
    page_title="AI Resume Analyzer",
    page_icon=":material/article:",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.html(Path(__file__).parent / "assets" / "editorial.css")
st.html("""
<div class="editorial-mast">
    <span class="editorial-brand">Resume Analyzer.</span>
    <span class="editorial-credit">Powered by Gemini</span>
</div>
<div class="editorial-hero">
    <h1>Understand your resume.<br><em>Find your fit.</em></h1>
    <p>Identify your skills, compare them with a job title or description,
        and get actionable feedback for your next opportunity.</p>
</div>
""")

col1, col2 = st.columns(2, gap="medium")
with col1:
    with st.container(key="upload-panel", border=True):
        st.subheader("Your resume")
        st.caption("Upload a text-based PDF or DOCX (up to 5 MB).")
        uploaded_file = st.file_uploader(
            "Upload your resume (PDF, DOCX)",
            type=["pdf", "docx"], max_upload_size=5,
            label_visibility="collapsed",
        )
with col2:
    with st.container(key="jd-panel", border=True):
        st.subheader("Target role")
        st.caption("Optional — enter a job title (e.g. AI Engineer) or paste a full JD.")
        jd_text = st.text_area(
            "Paste the Job Description here", max_chars=MAX_JD_CHARS,
            height=137, placeholder="AI Engineer or a full job description…",
            label_visibility="collapsed",
        ).strip()


# Consent is required before any resume or JD text is sent to Gemini.
st.caption("Privacy: analysis sends extracted resume and target-role text to Google Gemini. "
           "Remove sensitive personal information before uploading. Results stay in this session "
           "until inputs change or consent is withdrawn.")
consent = st.checkbox("I agree to send the extracted text to Gemini for analysis.")
data = uploaded_file.getvalue() if uploaded_file is not None else None
valid_size = data is not None and 0 < len(data) <= MAX_FILE_BYTES
key = input_key(uploaded_file.name, data, jd_text) if valid_size else None
analysis = sync_result(st.session_state, key, consent)

if uploaded_file is not None and not valid_size:
    st.error("Choose a non-empty PDF or DOCX file up to 5 MB.")

if st.button("Analyze Resume", type="primary", width="stretch", disabled=not (consent and valid_size)):
    try:
        def run_analysis():
            suffix, stream = validated_upload(uploaded_file.name, data)
            text = extract_pdf_text(stream) if suffix == ".pdf" else extract_docx_text(stream)
            return analyze_resume(text, jd_text)

        with st.spinner("Analyzing your resume..."):
            analysis = analyze_once(st.session_state, key, consent, run_analysis)
    except (ValueError, AnalysisError) as exc:
        st.error(str(exc))
        st.stop()
    except Exception:
        st.error("Analysis failed. Please check the application configuration and try again.")
        st.stop()

def format_score(value):
    return "N/A" if value is None else f"{value:.2f}%"


def skill_tags(values, variant="neutral"):
    """Render only escaped skill labels, not model-supplied HTML."""
    tags = "".join(
        f'<span class="editorial-chip editorial-chip--{variant}">{escape(skill)}</span>'
        for skill in values
    )
    st.html(f'<div class="editorial-chips">{tags}</div>')


if analysis is not None:
    profession = analysis["profession"]
    skills = analysis["resume_skills"]
    missing_resume_skills = analysis["missing_resume_skills"]
    matched_skills = analysis["matched_skills"]
    jd_missing_skills = analysis["missing_skills"]
    match_percentage = analysis["match_percentage"]
    resume_score = analysis["resume_score"]
    role_only = analysis.get("target_kind") == "role"
    exact_skills = analysis["exact_skills"]
    covered_skills = analysis["covered_skills"]
    related_skills = analysis["related_skills"]
    target_available = bool(matched_skills or jd_missing_skills or related_skills)
    score = match_percentage if jd_text else resume_score
    found_skills = matched_skills if jd_text else skills
    missing_skills = jd_missing_skills if jd_text else missing_resume_skills

    st.divider()
    st.header("Your analysis")
    with st.container(key="metrics-panel"):
        metric_cols = st.columns(4, gap="small")
        score_label = ("Est. Role Match" if role_only else "JD Match") if jd_text else "Resume Score"
        metric_cols[0].metric(score_label, format_score(score))
        metric_cols[1].metric("Matched Skills" if jd_text else "Found Skills", len(found_skills))
        metric_cols[2].metric("Related Skills", len(related_skills))
        metric_cols[3].metric("Missing Skills", len(missing_skills))

    with st.container(key="skill-panel", border=True):
        st.subheader("Skill coverage")
        if score is not None:
            st.progress(int(score))
        else:
            st.info("Score unavailable: no target skills were identified. Paste a full JD with required skills." if jd_text else "Score unavailable: no target skills were identified.")
        if role_only:
            st.caption("Estimated role match: matched / AI-suggested role skills × 100. "
                       "These are typical skills, not employer-specific JD requirements or an ATS score.")
        else:
            st.caption("Matched / identified target skills × 100. Without a JD, targets are "
                       "detected resume skills plus AI-suggested role gaps. This is estimated "
                       "skill coverage, not an ATS or hiring probability score.")
        st.caption("Exact and evidence-based matches count toward coverage. Related skills do not count.")
        st.markdown("**Detected profession**")
        st.text(profession)
        if jd_text:
            st.markdown("**Skills identified in your resume**")
            if skills:
                skill_tags(skills)
            else:
                st.info("No resume skills identified.")
        found_col, missing_col = st.columns(2, gap="medium")
        with found_col:
            st.markdown("**Exact matches**" if jd_text else "**Skills found**")
            display_skills = exact_skills if jd_text else skills
            if display_skills:
                skill_tags(display_skills, "matched")
            elif jd_text and not target_available:
                st.info("No target skills to compare. Your extracted resume skills are shown above.")
            else:
                st.info("No exact matches." if jd_text else "No resume skills identified.")
            if covered_skills:
                st.markdown("**Evidence-based matches**")
                skill_tags([f"{target} ← {', '.join(evidence)}"
                            for target, evidence in covered_skills.items()], "matched")
        with missing_col:
            st.markdown("**Related skills (not counted)**")
            if related_skills:
                skill_tags([f"{target} ← {', '.join(evidence)}"
                            for target, evidence in related_skills.items()], "related")
            else:
                st.caption("None identified.")
            st.markdown("**Suggested role gaps**" if role_only else ("**Missing JD skills**" if jd_text else "**Suggested skill gaps**"))
            if missing_skills:
                skill_tags(missing_skills, "missing")
            elif related_skills:
                st.info("No additional gaps identified; related skills still need verification.")
            elif score is not None:
                st.success("All identified target skills are covered.")
            else:
                st.info("No target skills available for comparison.")

    with st.container(key="review-panel", border=True):
        strengths_col, weaknesses_col = st.columns(2, gap="medium")
        with strengths_col:
            st.subheader("Strengths")
            for strength in analysis["strengths"]:
                st.markdown("- " + strength)
        with weaknesses_col:
            st.subheader("Areas for improvement")
            for weakness in analysis["weaknesses"]:
                st.markdown("- " + weakness)

    with st.container(key="feedback-panel", border=True):
        st.subheader("Recommendation")
        if score is None:
            st.info("Add a clearer resume or job description to calculate skill coverage.")
        elif score >= 80:
            st.success("Your resume is well-aligned with the identified target skills.")
        elif score >= 50:
            st.warning("Your resume has some of the identified target skills, with room for improvement.")
        else:
            st.warning("Consider developing more relevant skills for your target role.")
        with st.expander("View Gemini AI Feedback"):
            st.caption("AI-generated feedback may differ from the rule-based skill coverage above.")
            st.markdown(analysis["feedback"])

st.html('<footer class="editorial-footer">Made by Kaif · Python &amp; Streamlit</footer>')
