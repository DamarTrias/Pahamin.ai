import streamlit as st
from core.auth import cek_status_masih_aktif
from ui.auth import render_auth_ui
from ui.sidebar import sidebar_menu

st.set_page_config(
    page_title="Portal RAG Akademik",
    page_icon="📚",
    layout="wide",
)

# 1. Gerbang Login
if "auth_user_id" not in st.session_state:
    render_auth_ui()
    st.stop()

# 2. Pastikan akun masih berstatus aktif
cek_status_masih_aktif()

# 3. Jalankan halaman yang dipilih di sidebar
halaman = sidebar_menu()
halaman.run()