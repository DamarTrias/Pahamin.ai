import streamlit as st
from core.auth import daftar_user, login_user


def render_auth_ui():
    st.title("📚 Pahamin")
    tab_login, tab_register, tab_lupa = st.tabs(["Masuk", "Daftar", "Lupa Sandi"])

    with tab_login:
        with st.form("form_login"):
            email = st.text_input("Email", type="email", required=True)
            password = st.text_input("Kata Sandi", type="password", required=True)

            if st.form_submit_button("Masuk", type="primary"):
                try:
                    login_user(email, password)
                    st.rerun()
                except Exception as exc:
                    st.error(f"Gagal Login: {exc}")

    with tab_register:
        if st.session_state.get("daftar_berhasil"):
            st.success("Berhasil daftar! Tunggu persetujuan Admin sebelum masuk.")
            if st.button("Daftar Akun Lain"):
                st.session_state["daftar_berhasil"] = False
                st.rerun()
        else:
            with st.form("form_register", clear_on_submit=True):
                nama_baru = st.text_input("Nama Lengkap", required=True)
                email_baru = st.text_input("Email", type="email", required=True)
                pass_baru = st.text_input("Kata Sandi", type="password", required=True)

                if st.form_submit_button("Daftar", type="primary"):
                    try:
                        daftar_user(nama_baru, email_baru, pass_baru)
                        st.session_state["daftar_berhasil"] = True
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Gagal daftar: {exc}")

    with tab_lupa:
        st.info(
            "Jika lupa kata sandi, silakan hubungi Admin dan sebutkan email akun Anda "
            "agar Admin dapat mereset kata sandi melalui Admin Panel."
        )