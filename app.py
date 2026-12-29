import streamlit as st
from resume.pdf_reader import extract_pdf_text
from resume.docx_reader import extract_docx_text
from utils.gemini_analyzer import analyze_resume, AnalysisError
from resume.validation import validated_upload, MAX_FILE_BYTES, MAX_JD_CHARS
from utils.session_analysis import input_key, sync_result, analyze_once



st.set_page_config(
    page_title="AI-Powered Resume Analyzer",
    page_icon="📄",
    layout="wide"
)

with st.sidebar:

    st.header("About")

    st.write(
        """
        Upload your resume and compare it
        against a job description.
        """
    )

st.markdown("""
<div style='text-align:center'>
<h1>📄 AI Resume Analyzer</h1>
<h4>Get Resume Score, Skill Analysis & JD Match Percentage</h4>
</div>
""", unsafe_allow_html=True)

col1, col2 = st.columns(2)
with col1:

    st.markdown(
        """
        ## Upload Your Resume
        - Supported formats: PDF, DOCX
        - Get insights on your skills and resume score
        """
    )
    uploaded_file = st.file_uploader(
        "Upload your resume (PDF, DOCX)",
        type=["pdf", "docx"], max_upload_size=5
    )

with col2:

    st.markdown(
        """
        ## Job Description
        - Paste the job description here
        - Only skills will be analyzed
        """
    )
    jd_text = st.text_area("Paste the Job Description here", max_chars=MAX_JD_CHARS).strip()


# Consent is required before any resume or JD text is sent to Gemini.
st.caption("Privacy: analysis sends extracted resume and job-description text to Google Gemini. "
           "Remove sensitive personal information before uploading. Results stay in this session "
           "until inputs change or consent is withdrawn.")
consent = st.checkbox("I agree to send the extracted text to Gemini for analysis.")
data = uploaded_file.getvalue() if uploaded_file is not None else None
valid_size = data is not None and 0 < len(data) <= MAX_FILE_BYTES
key = input_key(uploaded_file.name, data, jd_text) if valid_size else None
analysis = sync_result(st.session_state, key, consent)

if uploaded_file is not None:
    st.write("File Name:", uploaded_file.name)
    if not valid_size:
        st.error("Choose a non-empty PDF or DOCX file up to 5 MB.")

if st.button("Analyze Resume", disabled=not (consent and valid_size)):
    try:
        def run_analysis():
            suffix, stream = validated_upload(uploaded_file.name, data)
            text = extract_pdf_text(stream) if suffix == ".pdf" else extract_docx_text(stream)
            return analyze_resume(text, jd_text)

        with st.spinner("🤖 Analyzing resume against job description..."):
            analysis = analyze_once(st.session_state, key, consent, run_analysis)
    except (ValueError, AnalysisError) as exc:
        st.error(str(exc))
        st.stop()
    except Exception:
        st.error("Analysis failed. Please check the application configuration and try again.")
        st.stop()

if analysis is not None:
    profession = analysis["profession"]
    skills = analysis["resume_skills"]
    missing_resume_skills = analysis["missing_resume_skills"]
    matched_skills = analysis["matched_skills"]
    jd_missing_skills = analysis["missing_skills"]
    match_percentage = analysis["match_percentage"]
    resume_score = analysis["resume_score"]
    score = match_percentage if jd_text else resume_score
    found_skills = matched_skills if jd_text else skills
    missing_skills = jd_missing_skills if jd_text else missing_resume_skills

    def format_score(value):
        return "N/A" if value is None else f"{value:.2f}%"

    if jd_text:
        st.subheader("JD Match Percentage")
        if match_percentage is not None:
            st.progress(int(match_percentage))
            st.success(f"Match Percentage: {format_score(match_percentage)}")
        else:
            st.info("No required skills were identified in the job description.")
        st.subheader("Matched Skills")
        if matched_skills:
            col1, col2 = st.columns(2)
            for i, skill in enumerate(matched_skills):
                with (col1 if i % 2 == 0 else col2):
                    st.success(skill)
        else:
            st.info("No matched JD skills found.")
        st.subheader("Missing JD Skills")
        if jd_missing_skills:
            for skill in jd_missing_skills:
                st.error(skill)
        elif match_percentage is not None:
            st.success("All identified required JD skills are present in your resume.")
        else:
            st.info("No target skills available for comparison.")

    st.subheader("🎯 Detected Profession")
    st.success(profession)

    st.subheader("🛠 Skills Identified")
    for skill in skills:
        st.info(skill)

    st.subheader("💪 Strengths")
    for strength in analysis["strengths"]:
        st.success(strength)

    st.subheader("⚠ Areas for Improvement")
    for weakness in analysis["weaknesses"]:
        st.warning(weakness)

    with st.expander("View Gemini AI Feedback"):
        st.markdown(analysis["feedback"])

    st.subheader("📊 Resume Metrics Dashboard")
    metric_cols = st.columns(4)
    metric_cols[0].metric("Resume Score", format_score(score))
    metric_cols[1].metric("Found Skills", len(found_skills))
    metric_cols[2].metric("Missing Skills", len(missing_skills))
    if jd_text:
        metric_cols[3].metric("JD Match", format_score(match_percentage),
                              f"{len(matched_skills)} skills matched" if match_percentage is not None else None)
    else:
        metric_cols[3].metric("JD Match", "N/A", "Add a job description")

    st.subheader("Skills Found in Resume")
    if found_skills:
        for skill in found_skills:
            st.success(skill)
    else:
        st.warning("No matching skills found.")

    st.subheader("Skills Missing from Resume")
    if missing_skills:
        for skill in missing_skills:
            st.error(skill)
    elif score is not None:
        st.success("All identified target skills are present.")
    else:
        st.info("No target skills available for comparison.")

    st.subheader("📜 Resume Score")
    if score is not None:
        st.progress(int(score))
        st.success(f"Your Resume Score is: {format_score(score)}")
    else:
        st.info("Score unavailable: no target skills were identified.")
    st.caption("Score = matched / identified target skills × 100. "
               "Without a JD, targets are detected resume skills plus AI-suggested role gaps. "
               "This is estimated skill coverage, not an ATS or hiring probability score.")

    st.subheader("💡 Resume Recommendation")
    if score is None:
        st.info("Add a clearer resume or job description to calculate skill coverage.")
    elif score >= 80:
        st.success("Excellent! Your resume is well-aligned with the desired skills.")
    elif score >= 50:
        st.warning("Good! Your resume has some of the required skills, but there's room for improvement.")
    else:
        st.error("Needs Improvement. Consider adding more relevant skills to your resume.")
    st.markdown("---")
    st.markdown(
        "<center>❤️ Built with Streamlit • Google Gemini • Python by Kaif</center>",
        unsafe_allow_html=True,
    )
