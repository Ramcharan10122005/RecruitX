# RecruitAI — AI Recruitment Copilot

An AI-powered recruitment assistant that parses resumes, extracts structured candidate profiles, scores candidates against job requirements with a fully explainable algorithm, and tracks them through a hiring pipeline — built for the Indian recruitment market.

🔗 **Live Demo:** https://recruitai-jakeer.streamlit.app

---

## ✨ Features

- 📄 **Resume Parsing** — Extracts text from PDF and DOCX resumes
- 🤖 **AI-Powered Candidate Extraction** — Optional Gemini, OpenAI, or Anthropic integration
- 🧠 **Rule-Based Fallback Engine** — Works even without an AI API key
- 🎯 **Explainable Candidate Scoring** — Transparent 100-point matching system
- 👤 **Candidate Management** — Store and manage structured candidate profiles
- 💼 **Job Management** — Define job requirements and matching criteria
- 📊 **Candidate Ranking** — Rank candidates based on job compatibility
- 🔄 **Hiring Pipeline** — Track candidates through recruitment stages
- 📈 **Recruitment Analytics** — Hiring funnel and skill-demand analytics
- 📥 **CSV Export** — Export candidate and recruitment data
- 🇮🇳 **Indian Recruitment Support** — Indian degrees, phone numbers, CTC/LPA, notice periods, and locations
- 🎨 **Premium UI** — Custom Streamlit interface with a modern glass-style design
- 🔐 **Privacy-Aware Design** — Local SQLite storage with optional external LLM processing

---

## 🚀 Quick Start

### 1. Clone the repository

```bash
git clone https://github.com/hellojakeer/RecruitAI.git
cd RecruitAI
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

Activate it:

**Windows:**

```bash
venv\Scripts\activate
```

**macOS / Linux:**

```bash
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file from the example:

**Windows:**

```bash
copy .env.example .env
```

**macOS / Linux:**

```bash
cp .env.example .env
```

If you want AI-powered candidate extraction, add your API key to `.env`:

```env
LLM_PROVIDER=gemini
GEMINI_API_KEY=your_api_key_here
```

> **Note:** RecruitAI can also run without an LLM API key using the built-in rule-based extraction engine.

### 5. Run the application

```bash
streamlit run app.py
```

The application will open at:

```text
http://localhost:8501
```

### 6. Start using RecruitAI

1. Upload a candidate resume in PDF or DOCX format.
2. RecruitAI extracts the candidate information.
3. Create or select a job.
4. Match the candidate against the job requirements.
5. Review the explainable candidate score.
6. Add candidates to the hiring pipeline.
7. Track recruitment progress through analytics.