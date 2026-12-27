import streamlit as st
from core.ai_service import ambil_daftar_sesi_chat, ambil_pesan_sesi, hapus_sesi_chat
from core.auth import is_admin, logout_user
from ui.admin import render_admin
from ui.chatbot import render_chatbot
from ui.dashboard import render_dashboard
from ui.documents import render_documents
from ui.flashcard import render_flashcard
from ui.quiz import render_quiz


def sidebar_menu():
    # 1. Tentukan daftar halaman menggunakan st.Page resmi Streamlit
    if is_admin():
        pages = [
            st.Page(
                render_admin,
                title="Admin Panel",
                icon=":material/admin_panel_settings:",
                url_path="admin",
                default=True,
            ),
        ]
    else:
        pages = [
            st.Page(
                render_dashboard,
                title="Dashboard",
                icon=":material/dashboard:",
                url_path="dashboard",
                default=True,
            ),
            st.Page(
                render_documents,
                title="Dokumen Kuliah",
                icon=":material/description:",
                url_path="dokumen",
            ),
            st.Page(
                render_chatbot,
                title="Chatbot & Sitasi",
                icon=":material/chat:",
                url_path="chatbot",
            ),
            st.Page(
                render_quiz,
                title="Generatif Soal",
                icon=":material/quiz:",
                url_path="quiz",
            ),
            st.Page(
                render_flashcard,
                title="Flashcard Pintar",
                icon=":material/style:",
                url_path="flashcard",
            ),
        ]

    # 2. Sembunyikan menu bawaan agar bisa pasang judul di atas tanpa panah ke bawah
    halaman_aktif = st.navigation(pages, position="hidden")

    # 3. Tampilkan Judul + Menu + Riwayat Chat + Akun di sidebar
    with st.sidebar:
        st.subheader(":material/school: Portal RAG Akademik")

        for halaman in pages:
            st.page_link(halaman, width="stretch")

        if halaman_aktif.title == "Chatbot & Sitasi":
            st.divider()
            if st.button("Chat Baru", icon=":material/edit_square:", width="stretch"):
                st.session_state["chat_session_id"] = None
                st.session_state["messages"] = []
                st.rerun()

            daftar_sesi = ambil_daftar_sesi_chat()
            if daftar_sesi:
                st.caption("Riwayat Chat")
                sesi_aktif = st.session_state.get("chat_session_id")
                for sesi in daftar_sesi:
                    if sesi["id"] == sesi_aktif:
                        tipe_tombol = "secondary"
                    else:
                        tipe_tombol = "tertiary"

                    col_judul, col_hapus = st.columns([4, 1], gap="xxsmall", vertical_alignment="center")
                    with col_judul:
                        if st.button(
                            sesi["title"],
                            key=f"sesi_{sesi['id']}",
                            type=tipe_tombol,
                            width="stretch",
                        ):
                            st.session_state["chat_session_id"] = sesi["id"]
                            st.session_state["messages"] = ambil_pesan_sesi(sesi["id"])
                            st.rerun()
                    with col_hapus:
                        if st.button(
                            "",
                            key=f"hapus_{sesi['id']}",
                            icon=":material/delete:",
                            type="tertiary",
                            help="Hapus percakapan ini",
                        ):
                            hapus_sesi_chat(sesi["id"])
                            if sesi["id"] == sesi_aktif:
                                st.session_state["chat_session_id"] = None
                                st.session_state["messages"] = []
                            st.rerun()
        else:
            st.space("xxlarge")

        st.divider()

        nama = st.session_state.get("auth_user_name", "Mahasiswa")

        col_foto, col_info = st.columns([0.6, 3.4], gap="xsmall", vertical_alignment="center")

        with col_foto:
            st.image(f"https://ui-avatars.com/api/?name={nama}&rounded=true&background=3b82f6&color=fff&bold=true", width=38)

        with col_info:
            with st.container(gap=None):
                st.markdown(f"**{nama}**")
                if is_admin():
                    peran = "Admin"
                else:
                    peran = "Mahasiswa"
                st.caption(peran)

        if st.button("Keluar", icon=":material/logout:", width="stretch"):
            logout_user()

    return halaman_aktif