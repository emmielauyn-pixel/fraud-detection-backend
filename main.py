import os, json, sqlite3
from datetime import datetime
from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()
client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY"),
    base_url=os.getenv("OPENAI_BASE_URL", "https://api.ttk.homes/v1")
)
app = FastAPI(title="RegVerify API")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"], allow_credentials=True)

CREATE_TABLE = (
    "CREATE TABLE IF NOT EXISTS evaluations ("
    "id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, email TEXT, phone TEXT, "
    "company TEXT, job_title TEXT, answers TEXT, timestamp TEXT, "
    "score INTEGER, label TEXT, created_at TEXT)"
)

def init_db():
    conn = sqlite3.connect("registrations.db")
    conn.execute(CREATE_TABLE)
    conn.commit()
    conn.close()
init_db()

class Registration(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    company: Optional[str] = None
    job_title: Optional[str] = None
    answers: Optional[str] = None
    timestamp: Optional[str] = None

DISPOSABLE = {"mailinator.com","guerrillamail.com","10minutemail.com","tempmail.com","throwaway.email","yopmail.com"}

WHITELISTED_DOMAINS = {
    "gmail.com", "googlemail.com",
    "yahoo.com", "yahoo.co.uk", "yahoo.com.hk",
    "hotmail.com", "outlook.com", "live.com", "msn.com",
    "icloud.com", "me.com", "mac.com",
    "protonmail.com", "proton.me",
    "qq.com", "163.com", "126.com",
    "hotmail.co.uk", "hotmail.com.hk",
}

def _phone_digits(phone: str) -> str:
    return "".join(c for c in phone if c.isdigit())

def _is_sequential(digits: str) -> bool:
    if len(digits) < 2:
        return False
    diffs = [int(digits[i + 1]) - int(digits[i]) for i in range(len(digits) - 1)]
    return all(d == 1 for d in diffs) or all(d == -1 for d in diffs)

def pre_check(reg):
    s = []
    if reg.email:
        parts = reg.email.split("@")
        if len(parts) == 2:
            d = parts[1].lower()
            if d in DISPOSABLE:
                s.append("Disposable email domain: {}".format(d))
        else:
            s.append("Invalid email format")
    if reg.name:
        n = reg.name.strip()
        if len(n.split()) < 2:
            s.append("Single-word name")
        if any(c.isdigit() for c in n):
            s.append("Name contains numbers")
        if n.lower() in ["test","admin","user","demo"]:
            s.append("Generic placeholder name")
    if reg.answers and len(reg.answers.strip()) < 5:
        s.append("Answer too short")

    if not reg.phone or not reg.phone.strip():
        s.append("No phone number provided — identity partially unverifiable")
    else:
        digits = _phone_digits(reg.phone)
        if len(digits) < 7:
            s.append("Phone number too short to be valid")
        elif len(digits) > 15:
            s.append("Phone number format invalid")
        else:
            if len(set(digits)) == 1:
                s.append("Phone number appears fabricated")
            elif _is_sequential(digits):
                s.append("Phone number appears fabricated")

    return s

def pattern_check(reg):
    s = []
    conn = sqlite3.connect("registrations.db")
    if reg.email:
        count = conn.execute("SELECT COUNT(*) FROM evaluations WHERE email=?", (reg.email,)).fetchone()[0]
        if count > 0:
            s.append("Email seen {} time(s) before".format(count))
        domain = reg.email.split("@")[1].lower() if "@" in reg.email else ""
        if domain and domain not in WHITELISTED_DOMAINS:
            domain_count = conn.execute("SELECT COUNT(*) FROM evaluations WHERE email LIKE ?", ("%@"+domain,)).fetchone()[0]
            if domain_count >= 3:
                s.append("Domain {} used {} times across registrations".format(domain, domain_count))
    if reg.name:
        name_count = conn.execute("SELECT COUNT(*) FROM evaluations WHERE LOWER(name)=?", (reg.name.strip().lower(),)).fetchone()[0]
        if name_count > 0:
            s.append("Name seen {} time(s) before".format(name_count))
    if reg.phone:
        phone_count = conn.execute("SELECT COUNT(*) FROM evaluations WHERE phone=?", (reg.phone,)).fetchone()[0]
        if phone_count >= 3:
            s.append("Phone number linked to {} prior registrations".format(phone_count))
    conn.close()
    return s

def history_check(reg):
    signals = []
    score_boost = 0
    enforce_min = ""
    email_count = 0
    phone_count = 0

    conn = sqlite3.connect("registrations.db")

    if reg.email:
        email_count = conn.execute(
            "SELECT COUNT(*) FROM evaluations WHERE email=?", (reg.email,)
        ).fetchone()[0]
        if email_count >= 20:
            score_boost = max(score_boost, 35)
            enforce_min = _escalate_min(enforce_min, "manual_review")
            signals.append(
                "Abnormal registration volume detected — possible bot or scraper "
                "(email seen {} times)".format(email_count)
            )
        elif email_count >= 10:
            score_boost = max(score_boost, 20)
            enforce_min = _escalate_min(enforce_min, "manual_review")
            signals.append(
                "High-frequency registrant: this email has registered {} times".format(email_count)
            )
        elif email_count >= 5:
            signals.append(
                "High-frequency registrant: this email has registered {} times".format(email_count)
            )

    if reg.phone:
        phone_count = conn.execute(
            "SELECT COUNT(*) FROM evaluations WHERE phone=?", (reg.phone,)
        ).fetchone()[0]
        if phone_count >= 20:
            score_boost = max(score_boost, 35)
            enforce_min = _escalate_min(enforce_min, "manual_review")
            signals.append(
                "Abnormal registration volume detected — possible bot or scraper "
                "(phone seen {} times)".format(phone_count)
            )
        elif phone_count >= 10:
            score_boost = max(score_boost, 20)
            enforce_min = _escalate_min(enforce_min, "manual_review")
            signals.append(
                "High-frequency registrant: this phone has registered {} times".format(phone_count)
            )
        elif phone_count >= 5:
            signals.append(
                "High-frequency registrant: this phone has registered {} times".format(phone_count)
            )

    if reg.name and reg.company:
        name_company_count = conn.execute(
            "SELECT COUNT(*) FROM evaluations WHERE LOWER(name)=? AND LOWER(company)=?",
            (reg.name.strip().lower(), reg.company.strip().lower())
        ).fetchone()[0]
        if name_company_count > 0:
            signals.append(
                "Name + company combination seen {} time(s) before".format(name_company_count)
            )

    conn.close()

    repeat_count = max(email_count, phone_count)
    summary = "Historical pattern check: {} prior registration(s) found for this identity".format(repeat_count)

    return signals, score_boost, enforce_min, repeat_count, summary

LABEL_ORDER = ["approve", "likely_approve", "manual_review", "quarantine", "reject", "blacklist"]

def _escalate_min(current, minimum):
    ci = LABEL_ORDER.index(current) if current in LABEL_ORDER else 0
    mi = LABEL_ORDER.index(minimum) if minimum in LABEL_ORDER else 0
    return LABEL_ORDER[max(ci, mi)]

def _score_to_label(score):
    if score <= 25:
        return "approve"
    if score <= 50:
        return "manual_review"
    if score <= 75:
        return "quarantine"
    return "blacklist"

# ---------------------------------------------------------------------------
# Core evaluation logic (shared by /evaluate and /api/verify)
# ---------------------------------------------------------------------------

async def _run_evaluation(reg: Registration):
    pre = pre_check(reg)
    patterns = pattern_check(reg)
    history_signals, score_boost, enforce_min, repeat_count, history_summary = history_check(reg)
    all_signals = pre + patterns + history_signals

    try:
        fields = [k for k, v in reg.dict().items() if v]
    except Exception:
        fields = [k for k, v in reg.model_dump().items() if v]

    prompt = (
        "You are a fraud detection engine. Return ONLY a JSON object, no markdown, no extra text.\n"
        "Name: {}\n"
        "Email: {}\n"
        "Phone: {}\n"
        "Company: {}\n"
        "Job Title: {}\n"
        "Answers: {}\n"
        "Pre-check flags: {}\n"
        "SCORING: 0-25=approve/likely_approve, 26-50=manual_review, 51-75=quarantine/reject, 76-100=reject/blacklist\n"
        'Return ONLY: {{"score":0,"label":"approve","confidence":"high","explanation":"reason","signals":[],"positive_signals":[]}}'
    ).format(
        reg.name or "NOT PROVIDED",
        reg.email or "NOT PROVIDED",
        reg.phone or "NOT PROVIDED",
        reg.company or "NOT PROVIDED",
        reg.job_title or "NOT PROVIDED",
        reg.answers or "NOT PROVIDED",
        all_signals if all_signals else "None"
    )

    response = client.chat.completions.create(
        model="deepseek-v4-flash-官价按量计费",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.2
    )
    raw = response.choices[0].message.content.strip()
    if "```" in raw:
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
        raw = raw.strip()
    start = raw.find("{")
    end = raw.rfind("}") + 1
    raw = raw[start:end]
    result = json.loads(raw)

    base_score = result.get("score", 50)
    adjusted_score = min(100, base_score + score_boost)
    result["score"] = adjusted_score

    derived_label = _score_to_label(adjusted_score)
    final_label = _escalate_min(derived_label, enforce_min)
    result["label"] = final_label

    result["signals"] = list(set(all_signals + result.get("signals", [])))
    result["pattern_signals"] = patterns
    result["history_signals"] = history_signals
    result["repeat_count"] = repeat_count
    result["audit_trail"] = {
        "rule_signals": pre,
        "pattern_signals": patterns,
        "history_signals": history_signals,
        "history_summary": history_summary,
        "score_boost_applied": score_boost,
        "base_score": base_score,
        "adjusted_score": adjusted_score,
        "model": "deepseek-v4-flash-官价按量计费",
        "fields_provided": fields,
        "evaluated_at": datetime.utcnow().isoformat() + "Z"
    }

    conn = sqlite3.connect("registrations.db")
    conn.execute(
        "INSERT INTO evaluations (name,email,phone,company,job_title,answers,timestamp,score,label,created_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
        (reg.name, reg.email, reg.phone, reg.company, reg.job_title, reg.answers, reg.timestamp,
         adjusted_score, result["label"], datetime.utcnow().isoformat())
    )
    conn.commit()
    conn.close()
    return result

# ---------------------------------------------------------------------------
# Original routes
# ---------------------------------------------------------------------------

@app.get("/health")
def health():
    return {"status": "ok", "version": "1.0.0"}

@app.post("/evaluate")
async def evaluate(reg: Registration):
    try:
        return await _run_evaluation(reg)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/history")
def history():
    conn = sqlite3.connect("registrations.db")
    rows = conn.execute("SELECT * FROM evaluations ORDER BY created_at DESC LIMIT 20").fetchall()
    conn.close()
    return [dict(zip(["id","name","email","phone","company","job_title","answers","timestamp","score","label","created_at"], r)) for r in rows]

# ---------------------------------------------------------------------------
# Alias routes
# ---------------------------------------------------------------------------

@app.get("/api/healthz")
def api_healthz():
    return {"status": "ok", "version": "1.0.0"}

@app.post("/api/verify")
async def api_verify(reg: Registration):
    try:
        return await _run_evaluation(reg)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/submissions")
def api_submissions():
    conn = sqlite3.connect("registrations.db")
    rows = conn.execute("SELECT * FROM evaluations ORDER BY created_at DESC LIMIT 20").fetchall()
    conn.close()
    return [dict(zip(["id","name","email","phone","company","job_title","answers","timestamp","score","label","created_at"], r)) for r in rows]

@app.get("/api/stats")
def api_stats():
    conn = sqlite3.connect("registrations.db")
    total = conn.execute("SELECT COUNT(*) FROM evaluations").fetchone()[0]
    label_rows = conn.execute("SELECT label, COUNT(*) FROM evaluations GROUP BY label").fetchall()
    avg_score = conn.execute("SELECT AVG(score) FROM evaluations").fetchone()[0]
    recent = conn.execute("SELECT COUNT(*) FROM evaluations WHERE created_at >= datetime('now','-24 hours')").fetchone()[0]
    conn.close()
    return {
        "total_submissions": total,
        "last_24h": recent,
        "average_score": round(avg_score, 1) if avg_score is not None else 0,
        "by_label": {row[0]: row[1] for row in label_rows}
    }
