"""
export_utils.py
------------------------------------------------------------
Builds downloadable CSV reports from candidate / pipeline data.
Kept dependency-light (pandas only) so exports work anywhere
the app is deployed.
"""

import pandas as pd
import io


def candidates_to_csv(candidates: list) -> bytes:
    if not candidates:
        return b""

    rows = []
    for c in candidates:
        rows.append({
            "Name": c.get("name", ""),
            "Email": c.get("email", ""),
            "Phone": c.get("phone", ""),
            "Education": c.get("education", ""),
            "Skills": ", ".join(c.get("skills", [])) if isinstance(c.get("skills"), list) else c.get("skills", ""),
            "Experience (yrs)": c.get("experience_years", ""),
            "Location": c.get("location", ""),
            "Notice Period": c.get("notice_period", ""),
            "Current CTC": c.get("current_ctc", ""),
            "Expected CTC": c.get("expected_ctc", ""),
            "Match Score": c.get("match_score", ""),
            "Verdict": c.get("verdict", ""),
        })

    df = pd.DataFrame(rows)
    buffer = io.StringIO()
    df.to_csv(buffer, index=False)
    return buffer.getvalue().encode("utf-8")


def pipeline_summary_to_csv(summary: dict) -> bytes:
    df = pd.DataFrame(list(summary.items()), columns=["Stage", "Count"])
    buffer = io.StringIO()
    df.to_csv(buffer, index=False)
    return buffer.getvalue().encode("utf-8")
