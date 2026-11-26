
# RecruitX — AI Recruitment Copilot

An AI-powered recruitment assistant that simplifies the hiring process by parsing resumes, extracting structured candidate profiles, scoring candidates against job requirements using a fully explainable algorithm, and managing candidates throughout the hiring pipeline.

Built to make recruitment smarter, faster, and more transparent, with dedicated support for the Indian recruitment market.

---

## ✨ Features

- 📄 **Resume Parsing** — Extracts candidate information from PDF and DOCX resumes.
- 🤖 **AI-Powered Candidate Extraction** — Supports Gemini, OpenAI, and Anthropic integrations.
- 🧠 **Rule-Based Fallback Engine** — Works even without an AI API key.
- 🎯 **Explainable Candidate Scoring** — Transparent 100-point candidate-to-job matching system.
- 👤 **Candidate Management** — Store, organize, and manage structured candidate profiles.
- 💼 **Job Management** — Create job listings and define required skills, experience, and qualifications.
- 📊 **Candidate Ranking** — Rank candidates based on job compatibility.
- 🔄 **Hiring Pipeline** — Track candidates through different recruitment stages.
- 📈 **Recruitment Analytics** — Visualize hiring funnels and analyze skill demand.
- 📥 **CSV Export** — Export candidate and recruitment data.
- 🇮🇳 **Indian Recruitment Support** — Supports Indian degrees, phone numbers, CTC/LPA, notice periods, and locations.
- 🎨 **Premium UI** — Modern Streamlit interface with a custom glass-style design.
- 🔐 **Privacy-Aware Design** — Local SQLite storage with optional external LLM processing.

---

## 🛠️ Tech Stack

- **Programming Language:** Python
- **Frontend:** Streamlit
- **Database:** SQLite
- **AI/LLM Integration:** Google Gemini, OpenAI, Anthropic
- **Resume Processing:** PDF and DOCX parsing
- **Data Processing:** Pandas
- **Data Export:** CSV

---

## 🚀 Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/Ramcharan10122005/RecruitX.git
cd RecruitX
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

Activate the environment:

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

To enable AI-powered candidate extraction, configure your preferred LLM provider in `.env`:

```env
LLM_PROVIDER=gemini
GEMINI_API_KEY=your_api_key_here
```

RecruitX also supports OpenAI and Anthropic integrations.

> **Note:** An LLM API key is optional. The built-in rule-based extraction engine allows RecruitX to operate without external AI API access.

### 5. Run the application

```bash
streamlit run app.py
```

The application will be available at:

```text
http://localhost:8501
```

---

## 📖 How It Works

1. **Upload Resume** — Upload candidate resumes in PDF or DOCX format.
2. **Extract Information** — RecruitX parses resumes and generates structured candidate profiles.
3. **Create Job Requirements** — Define job roles, required skills, and experience criteria.
4. **Evaluate Candidates** — Match candidate profiles against job requirements.
5. **Analyze Scores** — Review transparent scoring breakdowns and candidate rankings.
6. **Manage Hiring Pipeline** — Move candidates through recruitment stages.
7. **Track Analytics** — Monitor recruitment progress through visual analytics.

---

## 📂 Project Structure

```text
RecruitX/
│
├── app.py
├── requirements.txt
├── .env.example
├── .gitignore
│
├── database/
│   ├── database.py
│   └── _init_.py
│
├── utils/
│   ├── candidate_extractor.py
│   ├── export_utils.py
│   ├── resume_parser.py
│   └── scoring.py
│
└── .streamlit/
    └── config.toml
```

---

## 🔒 Privacy & Security

- Candidate data is stored locally using SQLite.
- External LLM processing is optional.
- API keys should be stored in environment variables.
- Never commit your `.env` file or expose API credentials publicly.

---

## 🎯 Project Goal

RecruitX aims to simplify recruitment by combining automated resume parsing, explainable candidate scoring, intelligent matching, and hiring pipeline management into a single platform.

**RecruitX — Smarter Hiring. Better Matches.**
