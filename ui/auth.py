import streamlit as st
from core.auth import daftar_user, kirim_otp_reset, login_user, reset_sandi_dengan_otp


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
            st.success("Berhasil daftar! Persetujuan Admin diproses maksimal 1x24 jam. Notifikasi akan dikirim ke email Anda setelah disetujui.")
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
        if st.session_state.get("reset_berhasil"):
            st.success("Kata sandi berhasil diperbarui! Silakan masuk di tab Masuk.")

        if "otp_email" not in st.session_state:
            # Tahap 1: User memasukkan email untuk dikirimi OTP
            with st.form("form_kirim_otp"):
                email_reset = st.text_input("Email Terdaftar", type="email", required=True)
                if st.form_submit_button("Kirim Kode OTP", type="primary"):
                    try:
                        kirim_otp_reset(email_reset)
                        st.session_state["otp_email"] = email_reset.strip().lower()
                        st.session_state["reset_berhasil"] = False
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Gagal mengirim OTP: {exc}")
        else:
            # Tahap 2: User memasukkan kode OTP 6 digit + kata sandi baru
            email_otp = st.session_state["otp_email"]
            st.info(f"Kode OTP telah dikirim ke {email_otp}. Cek kotak masuk atau folder Spam.")
            with st.form("form_verifikasi_otp"):
                kode_otp = st.text_input("Kode OTP (6 digit)", required=True)
                sandi_baru = st.text_input("Kata Sandi Baru (minimal 6 karakter)", type="password", required=True)
                if st.form_submit_button("Simpan Kata Sandi Baru", type="primary"):
                    try:
                        reset_sandi_dengan_otp(email_otp, kode_otp, sandi_baru)
                        del st.session_state["otp_email"]
                        st.session_state["reset_berhasil"] = True
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Gagal mereset kata sandi: {exc}")

            if st.button("Ganti Email / Kirim Ulang OTP"):
                del st.session_state["otp_email"]
                st.rerun()