python3 -c "
import os
code = '''import os, json, sqlite3
from datetime import datetime
from typing import Optional, List
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()
client = OpenAI(api_key=os.getenv(\"OPENAI_API_KEY\"), base_url=os.getenv(\"OPENAI_BASE_URL\", \"https://api.ttk.homes/v1\"))
app = FastAPI(title=\"RegVerify API\")
app.add_middleware(CORSMiddleware, allow_origins=[\"*\"], allow_methods=[\"*\"], allow_headers=[\"*\"], allow_credentials=True)

CREATE_TABLE = \"CREATE TABLE IF NOT EXISTS evaluations (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, email TEXT, phone TEXT, company TEXT, job_title TEXT, answers TEXT, timestamp TEXT, score INTEGER, label TEXT, created_at TEXT)\"

def init_db():
    conn = sqlite3.connect(\"registrations.db\")
    conn.execute(CREATE_TABLE)
    conn.commit()
    conn.close()
init_db()
'''
with open('main.py', 'w') as f:
    f.write(code)
print('Written OK')
"