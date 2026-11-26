"""
candidate_extractor.py
------------------------------------------------------------
Turns raw resume text into a structured candidate dict:

    {
        "name", "email", "phone", "education", "skills" (list),
        "experience", "experience_years" (float), "projects",
        "certifications", "notice_period", "current_ctc",
        "expected_ctc", "location", "extraction_mode"
    }

Two engines:

  1. LLM engine (Gemini / OpenAI / Anthropic) — used when
     LLM_PROVIDER is set in the environment and the matching
     API key is present. Higher accuracy, handles messy/creative
     resume formats.

  2. Rule-based engine — regex + keyword dictionaries. Zero
     dependencies, zero API keys, zero network calls. Used
     automatically as a fallback whenever the LLM call fails
     or isn't configured, so the app NEVER breaks in a live demo.

This dual-engine design is a deliberate reliability decision —
see README "Why a rule-based fallback?" for the competition/viva
talking point.
"""

import os
import re
import json

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "none").lower()

# ------------------------------------------------------------
# Reference dictionaries for the rule-based engine
# ------------------------------------------------------------

SKILL_KEYWORDS = [
    # Languages
    "python", "java", "javascript", "typescript", "c++", "c#", "go", "rust",
    "kotlin", "swift", "php", "ruby", "scala", "r", "sql", "html", "css",
    # Frameworks / libraries
    "react", "angular", "vue", "next.js", "node.js", "express", "django",
    "flask", "fastapi", "spring", "spring boot", ".net", "streamlit",
    "langchain", "langgraph", "tensorflow", "pytorch", "scikit-learn",
    "pandas", "numpy", "opencv",
    # Data / infra
    "mysql", "postgresql", "mongodb", "redis", "sqlite", "firebase",
    "docker", "kubernetes", "aws", "azure", "gcp", "git", "github",
    "ci/cd", "jenkins", "linux", "nginx",
    # HR-tech / domain relevant
    "excel", "power bi", "tableau", "jira", "figma",
    # Soft/process
    "agile", "scrum", "rest api", "graphql", "microservices",
]

DEGREE_KEYWORDS = [
    "b.tech", "btech", "b.e", "be ", "m.tech", "mtech", "b.sc", "bsc",
    "m.sc", "msc", "mba", "bca", "mca", "b.com", "bcom", "phd", "diploma",
    "bachelor", "master",
]

TIER1_COLLEGES = [
    "iit", "nit", "bits pilani", "iiit", "vit", "manipal", "iisc",
]

EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
PHONE_RE = re.compile(r"(?:\+91[-\s]?)?[6-9]\d{9}\b")
EXPERIENCE_YEARS_RE = re.compile(
    r"(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)\s*(?:of)?\s*(?:experience)?",
    re.IGNORECASE,
)
NOTICE_PERIOD_RE = re.compile(
    r"(immediate|15\s*days?|30\s*days?|45\s*days?|60\s*days?|90\s*days?|"
    r"1\s*month|2\s*months?|3\s*months?)\s*(?:notice)?",
    re.IGNORECASE,
)
CTC_RE = re.compile(
    r"(\d+(?:\.\d+)?)\s*(?:lpa|lakhs?|l\b)", re.IGNORECASE
)


def extract_candidate_info(resume_text: str) -> dict:
    """Main entry point. Tries the configured LLM, falls back to rules."""

    if LLM_PROVIDER in ("gemini", "openai", "anthropic"):
        try:
            result = _extract_with_llm(resume_text, LLM_PROVIDER)
            if result:
                result["extraction_mode"] = "llm"
                return _normalize(result)
        except Exception:
            # Silent, deliberate fallback — never let an API hiccup
            # break the screening flow during a live demo.
            pass

    result = _extract_rule_based(resume_text)
    result["extraction_mode"] = "rule_based"
    return _normalize(result)


def _normalize(candidate: dict) -> dict:
    """Guarantee every expected key exists with a sane default."""
    defaults = {
        "name": "Unknown Candidate",
        "email": "Not detected",
        "phone": "Not detected",
        "education": "Not detected",
        "skills": [],
        "experience": "Not detected",
        "experience_years": 0,
        "projects": "Not detected",
        "certifications": "Not detected",
        "notice_period": "Not specified",
        "current_ctc": "Not specified",
        "expected_ctc": "Not specified",
        "location": "Not detected",
        "extraction_mode": "rule_based",
    }
    for k, v in defaults.items():
        candidate.setdefault(k, v)
    if isinstance(candidate["skills"], str):
        candidate["skills"] = [s.strip() for s in candidate["skills"].split(",") if s.strip()]
    return candidate


# ------------------------------------------------------------
# RULE-BASED ENGINE
# ------------------------------------------------------------

def _extract_rule_based(text: str) -> dict:
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    lower_text = text.lower()

    email_match = EMAIL_RE.search(text)
    phone_match = PHONE_RE.search(text)

    name = _guess_name(lines, email_match)
    education = _guess_education(lower_text, text)
    skills = _guess_skills(lower_text)
    experience_years = _guess_experience_years(lower_text)
    notice_period = _guess_notice_period(lower_text)
    current_ctc, expected_ctc = _guess_ctc(lower_text)
    location = _guess_location(text)
    projects = _guess_section(text, ["projects", "personal projects", "academic projects"])
    certifications = _guess_section(text, ["certifications", "certificates", "licenses"])
    experience_section = _guess_section(
        text, ["experience", "work experience", "professional experience", "internships"]
    )

    return {
        "name": name,
        "email": email_match.group(0) if email_match else "Not detected",
        "phone": phone_match.group(0) if phone_match else "Not detected",
        "education": education,
        "skills": skills,
        "experience": experience_section or "Not detected",
        "experience_years": experience_years,
        "projects": projects or "Not detected",
        "certifications": certifications or "Not detected",
        "notice_period": notice_period,
        "current_ctc": current_ctc,
        "expected_ctc": expected_ctc,
        "location": location,
    }


def _guess_name(lines, email_match) -> str:
    """Heuristic: name is usually the first short line before contact info,
    and doesn't contain digits, @ or long text."""
    for line in lines[:6]:
        if email_match and email_match.group(0) in line:
            continue
        if PHONE_RE.search(line):
            continue
        words = line.split()
        if 1 <= len(words) <= 4 and not any(ch.isdigit() for ch in line) and "@" not in line:
            # Avoid section headers like "RESUME" / "CURRICULUM VITAE"
            if line.strip().lower() not in ("resume", "curriculum vitae", "cv"):
                return line.strip()
    return "Unknown Candidate"


def _guess_education(lower_text, original_text) -> str:
    found_degrees = [d for d in DEGREE_KEYWORDS if d in lower_text]
    tier1 = [c for c in TIER1_COLLEGES if c in lower_text]

    section = _guess_section(original_text, ["education", "academic background", "qualifications"])
    if section:
        return section

    if found_degrees:
        label = found_degrees[0].upper().replace(".", ".")
        if tier1:
            return f"{label} — Tier-1 institute ({tier1[0].upper()})"
        return label
    return "Not detected"


def _guess_skills(lower_text) -> list:
    found = []
    for skill in SKILL_KEYWORDS:
        pattern = r"\b" + re.escape(skill) + r"\b"
        if re.search(pattern, lower_text):
            found.append(skill)
    # De-dup while preserving a readable order, cap for display sanity
    return sorted(set(found))[:25]


def _guess_experience_years(lower_text) -> float:
    matches = EXPERIENCE_YEARS_RE.findall(lower_text)
    if matches:
        try:
            return max(float(m) for m in matches)
        except ValueError:
            return 0
    return 0


def _guess_notice_period(lower_text) -> str:
    match = NOTICE_PERIOD_RE.search(lower_text)
    return match.group(1).strip().title() if match else "Not specified"


def _guess_ctc(lower_text):
    matches = CTC_RE.findall(lower_text)
    if len(matches) >= 2:
        return f"{matches[0]} LPA", f"{matches[1]} LPA"
    elif len(matches) == 1:
        return f"{matches[0]} LPA", "Not specified"
    return "Not specified", "Not specified"


def _guess_location(text: str) -> str:
    indian_cities = [
        "bangalore", "bengaluru", "hyderabad", "mumbai", "delhi", "pune",
        "chennai", "kolkata", "gurgaon", "gurugram", "noida", "ahmedabad",
        "kochi", "coimbatore", "jaipur", "indore", "chandigarh",
    ]
    lower_text = text.lower()
    for city in indian_cities:
        if city in lower_text:
            return city.title()
    return "Not detected"


def _guess_section(text: str, headers: list) -> str:
    """Grab the block of text under a section header until the next
    ALL-CAPS-looking header or a blank double line."""
    lines = text.splitlines()
    lower_lines = [l.strip().lower() for l in lines]

    for header in headers:
        for i, line in enumerate(lower_lines):
            if line == header or line.startswith(header + ":") or (header in line and len(line) < len(header) + 6):
                block = []
                for j in range(i + 1, min(i + 15, len(lines))):
                    candidate_line = lines[j].strip()
                    if not candidate_line:
                        if block:
                            break
                        continue
                    # Stop if we hit what looks like another section header
                    if candidate_line.isupper() and len(candidate_line.split()) <= 4:
                        break
                    block.append(candidate_line)
                if block:
                    return " ".join(block)[:600]
    return ""


# ------------------------------------------------------------
# LLM ENGINE (optional — only runs if provider + key configured)
# ------------------------------------------------------------

EXTRACTION_PROMPT = """You are a resume parser for an Indian recruitment platform.
Extract the following fields from the resume text as strict JSON only
(no markdown, no commentary):

{{
  "name": "",
  "email": "",
  "phone": "",
  "education": "",
  "skills": ["skill1", "skill2"],
  "experience": "short summary of work experience",
  "experience_years": 0,
  "projects": "short summary",
  "certifications": "short summary",
  "notice_period": "",
  "current_ctc": "",
  "expected_ctc": "",
  "location": ""
}}

If a field is not present in the resume, use an empty string (or empty
list for skills, 0 for experience_years). Resume text:

---
{resume_text}
---
"""


def _extract_with_llm(resume_text: str, provider: str) -> dict:
    prompt = EXTRACTION_PROMPT.format(resume_text=resume_text[:6000])

    if provider == "gemini":
        raw = _call_gemini(prompt)
    elif provider == "openai":
        raw = _call_openai(prompt)
    elif provider == "anthropic":
        raw = _call_anthropic(prompt)
    else:
        return None

    cleaned = raw.strip().strip("`")
    if cleaned.lower().startswith("json"):
        cleaned = cleaned[4:].strip()

    return json.loads(cleaned)


def _call_gemini(prompt: str) -> str:
    import google.generativeai as genai
    genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
    model = genai.GenerativeModel("gemini-1.5-flash")
    response = model.generate_content(prompt)
    return response.text


def _call_openai(prompt: str) -> str:
    from openai import OpenAI
    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        temperature=0,
    )
    return response.choices[0].message.content


def _call_anthropic(prompt: str) -> str:
    import anthropic
    client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1000,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.content[0].text
