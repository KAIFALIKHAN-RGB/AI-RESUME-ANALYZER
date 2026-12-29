# 🚀 AI Resume Analyzer

🌐 Live Demo: https://kaif-ai-resume-analyzer.streamlit.app/

📂 GitHub Repository: https://github.com/KAIFALIKHAN-RGB/AI-RESUME-ANALYZER

⭐ An AI-powered Resume Analyzer built with Python, Streamlit, and Google's Gemini AI. The application analyzes resumes, detects profession-specific skills, identifies skill gaps, calculates a resume score, and provides personalized AI feedback. It also supports Job Description (JD) matching to evaluate how well a resume aligns with a target role.

---

## ✨ Features

- 📄 Upload resumes in PDF and DOCX formats
- 🤖 AI-powered resume analysis using Google Gemini
- 👨‍💼 Automatic profession detection
- 🛠️ Extract key technical skills
- 📊 Resume scoring
- 🎯 Profession-specific missing skill analysis
- 💪 Strength and weakness identification
- 📝 Personalized AI-generated feedback
- 📋 Job Description (JD) matching
- ✅ Matched skills detection
- ❌ Missing JD skills identification
- 📈 Resume-to-JD match percentage

---

## 🛠️ Tech Stack

- Python
- Streamlit
- Google Gemini API
- PyPDF2
- python-docx
- Pandas
- NumPy

---

## 📂 Project Structure

AI-RESUME-ANALYZER/
│
├── analyzer/
├── resume/
├── screenshots/
├── utils/
├── app.py
├── requirements.txt
├── README.md
└── .gitignore
---

## ⚙️ Installation

Clone the repository:

git clone https://github.com/KAIFALIKHAN-RGB/AI-RESUME-ANALYZER.git
cd AI-RESUME-ANALYZER
Install dependencies:

pip install -r requirements.txt

Set the `GEMINI_API_KEY` environment variable or set it in local Streamlit secrets; never commit the key.
---

## ▶️ Run the Application

streamlit run app.py
The application will open automatically in your browser.

---

## 📋 How to Use

1. Upload your resume (PDF or DOCX).
2. (Optional) Enter a job title (e.g. AI Engineer) or paste a full Job Description.
3. Read the privacy notice and give consent, then click **Analyze Resume**.
4. View:
   - Estimated role match, JD match, or resume-only coverage
   - Profession Detection
   - Skills Extracted
   - Exact and evidence-based matches, related skills, and missing skills
   - Strengths & Weaknesses
   - AI Feedback
   - JD Match Percentage

---

## Scoring, reliability and privacy

- Gemini extracts skills and feedback; Pydantic validates the response. Invalid or empty output is an explicit error, not a zero score.
- Python deduplicates and normalizes known skill aliases (for example JS / JavaScript), then computes coverage as matched unique target skills / unique target skills × 100. Exact aliases and explicit directional evidence count as matches; related experience does not.
- Short inputs recognizable as job titles (e.g. AI Engineer) use AI-suggested typical role skills and display an **estimated role match**, not a JD match. A full JD uses only its explicitly stated required skills. Without a target, targets are the union of identified resume skills and AI-suggested missing role skills. No targets means N/A, not a perfect or zero score.
- This is estimated skill coverage, not an ATS score or hiring probability. Extraction is model-based and can change between calls; the formula is deterministic for the same extracted lists. The curated evidence rules in `analyzer/jd_matcher.py` recognize specific tools for broader requirements (e.g. ChromaDB → vector databases, FastAPI → APIs). The reverse does not hold. RAG or Gemini API experience is related to LLMs, not evidence of general LLM fundamentals. Related and missing targets remain in the denominator; related targets are shown separately and earn no credit. These rules are intentionally incomplete, not a universal semantic matcher. AI feedback is generated separately and may differ from the rule-based results.
- A successful result is reused only in the current Streamlit session and for identical inputs. Changing inputs or withdrawing consent clears it from the session cache. Failed calls can be retried.
- Requests use a 30-second timeout per attempt and up to three attempts for transient errors, with short backoff. Provider-side processing and retries may still incur charges.
- PDF/DOCX uploads are limited to 5 MB, text-based PDFs to 50 pages, extracted resume text to 40,000 characters and JD text to 20,000 characters. Corrupt, encrypted or empty documents are rejected. Scanned PDFs require OCR outside the app.
- With consent, extracted text is sent to Google Gemini. Avoid uploading personal or sensitive information; Google's handling of requests is governed by its own policies. No cross-user analysis cache is used.

## Tests

```bash
python -m pip install -r requirements.txt -r requirements-dev.txt
python -m pytest -q
```

Tests mock Gemini; no API key or real resume is needed. GitHub Actions runs the suite on pull requests and relevant branch pushes.

---

## Interface

The Streamlit app uses a warm editorial theme with locally hosted Playfair Display and Inter fonts (SIL Open Font License; copies in `static/fonts/`). The presentation layer is configured in `.streamlit/config.toml` and `assets/editorial.css`. The analysis, scoring, validation and privacy workflow are unchanged.

## 📸 Screenshots (previous interface)

These screenshots show the original layout and workflow; the current interface uses the editorial theme described above.

### 🏠 Home Page

![Home](screenshots/home.png)

### 📊 Skills Analysis

![Skills Analysis](screenshots/skills-analysis.png)

### 🎯 JD Matching

![JD Match](screenshots/jd-match.png)

### 🤖 Gemini AI Feedback

![Gemini Feedback](screenshots/gemini-feedback.png)

---

## 🔮 Future Improvements

- ATS Compatibility Analysis
- Resume Keyword Optimization
- PDF Report Download
- Multi-language Resume Support
- Interview Preparation Suggestions
- Authentication & User Dashboard

---

## 🤝 Contributing

Contributions are welcome!

1. Fork the repository
2. Create a new branch
3. Commit your changes
4. Open a Pull Request

---

## 👨‍💻 Author

Kaif

Computer Science Undergraduate | AI & Software Development Enthusiast

GitHub: https://github.com/KAIFALIKHAN-RGB

LinkedIn: https://www.linkedin.com/in/kaif-ali-khan-0261a1359/

---

## ⭐️ Support

If you found this project useful, please consider giving it a ⭐️ on GitHub.
