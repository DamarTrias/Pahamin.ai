import streamlit as st
from google import genai
from supabase import create_client, Client
from langchain_groq import ChatGroq
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from core import config


def get_supabase() -> Client:
    if not config.SUPABASE_KEY:
        raise ValueError("SUPABASE_KEY (anon key) belum diisi di .env.")
    if "supabase" not in st.session_state:
        st.session_state["supabase"] = create_client(
            config.SUPABASE_URL,
            config.SUPABASE_KEY,
        )
    return st.session_state["supabase"]


@st.cache_resource
def get_supabase_admin() -> Client:
    if not config.SUPABASE_SERVICE_KEY:
        raise ValueError("SUPABASE_SERVICE_KEY belum diisi di .env.")
    return create_client(
        config.SUPABASE_URL,
        config.SUPABASE_SERVICE_KEY,
    )


@st.cache_resource
def get_llm():
    return ChatGroq(
        model_name=config.LLM_MODEL,
        groq_api_key=config.GROQ_API_KEY,
    )


@st.cache_resource
def get_embed():
    return GoogleGenerativeAIEmbeddings(
        model=config.EMBEDDING_MODEL,
        google_api_key=config.GEMINI_API_KEY,
        output_dimensionality=768,
    )


@st.cache_resource
def get_vision():
    return genai.Client(api_key=config.GEMINI_API_KEY)
