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
    return s

def pattern_check(reg):
    s = []
    conn = sqlite3.connect("registrations.db")
    if reg.email:
        count = conn.execute("SELECT COUNT(*) FROM evaluations WHERE email=?", (reg.email,)).fetchone()[0]
        if count > 0:
            s.append("Email seen {} time(s) before".format(count))
        domain = reg.email.split("@")[1].lower() if "@" in reg.email else ""
        if domain:
            domain_count = conn.execute("SELECT COUNT(*) FROM evaluations WHERE email LIKE ?", ("%@"+domain,)).fetchone()[0]
            if domain_count >= 3:
                s.append("Domain {} used {} times across registrations".format(domain, domain_count))
    if reg.name:
        name_count = conn.execute("SELECT COUNT(*) FROM evaluations WHERE LOWER(name)=?", (reg.name.strip().lower(),)).fetchone()[0]
        if name_count > 0:
            s.append("Name seen {} time(s) before".format(name_count))
    if reg.phone:
        phone_count = conn.execute("SELECT COUNT(*) FROM evaluations WHERE phone=?", (reg.phone,)).fetchone()[0]
        if phone_count > 0:
            s.append("Phone number seen {} time(s) before".format(phone_count))
    conn.close()
    return s

@app.get("/api/health")
def health():
    return {"status": "ok", "version": "1.0.0"}

@app.post("/api/evaluate")
async def evaluate(reg: Registration):
    pre = pre_check(reg)
    patterns = pattern_check(reg)
    all_signals = pre + patterns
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
    try:
        response = client.chat.completions.create(
            model="deepseek-v4-flash",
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
        result["signals"] = list(set(all_signals + result.get("signals", [])))
        result["pattern_signals"] = patterns
        result["audit_trail"] = {
            "rule_signals": pre,
            "pattern_signals": patterns,
            "model": "deepseek-v4-flash",
            "fields_provided": fields,
            "evaluated_at": datetime.utcnow().isoformat() + "Z"
        }
        conn = sqlite3.connect("registrations.db")
        conn.execute(
            "INSERT INTO evaluations (name,email,phone,company,job_title,answers,timestamp,score,label,created_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (reg.name, reg.email, reg.phone, reg.company, reg.job_title, reg.answers, reg.timestamp,
             result.get("score", 50), result.get("label", "manual_review"), datetime.utcnow().isoformat())
        )
        conn.commit()
        conn.close()
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/history")
def history():
    conn = sqlite3.connect("registrations.db")
    rows = conn.execute("SELECT * FROM evaluations ORDER BY created_at DESC LIMIT 20").fetchall()
    conn.close()
    return [dict(zip(["id","name","email","phone","company","job_title","answers","timestamp","score","label","created_at"], r)) for r in rows]
