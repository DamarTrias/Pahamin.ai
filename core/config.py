import os
import streamlit as st
from dotenv import load_dotenv

load_dotenv()


def ambil_env(nama: str, default: str = "") -> str:
    nilai = os.getenv(nama)
    if not nilai:
        try:
            if nama in st.secrets:
                nilai = str(st.secrets[nama])
        except Exception:
            pass
    if nilai:
        return nilai.strip().strip('"').strip("'").strip()
    return default


SUPABASE_URL = ambil_env("SUPABASE_URL")
SUPABASE_KEY = ambil_env("SUPABASE_KEY")
SUPABASE_SERVICE_KEY = ambil_env("SUPABASE_SERVICE_KEY")

GROQ_API_KEY = ambil_env("GROQ_API_KEY")
GEMINI_API_KEY = ambil_env("GEMINI_API_KEY")

LLM_MODEL = ambil_env("LLM_MODEL", "openai/gpt-oss-120b")
EMBEDDING_MODEL = ambil_env("EMBEDDING_MODEL", "models/gemini-embedding-001")

SMTP_EMAIL = ambil_env("SMTP_EMAIL")
SMTP_PASSWORD = ambil_env("SMTP_PASSWORD")