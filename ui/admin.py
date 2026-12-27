import streamlit as st
from core.auth import (
    ambil_daftar_mahasiswa,
    is_admin,
    reset_password_mahasiswa,
    ubah_status_mahasiswa,
)


def render_admin():
    st.title("Admin Panel")
    st.caption("Pilih mahasiswa lewat kotak centang untuk mengubah status akses atau mereset kata sandinya.")

    if not is_admin():
        st.error("Halaman ini khusus Admin.")
        return

    daftar = ambil_daftar_mahasiswa()
    if not daftar:
        st.info("Belum ada mahasiswa yang mendaftar.")
        return

    # Tabel resmi dokumentasi Streamlit dengan checkbox bawaan
    tabel = st.dataframe(
        daftar,
        column_order=("email", "status"),
        column_config={
            "email": "Email Mahasiswa",
            "status": "Status",
        },
        hide_index=True,
        on_select="rerun",
        selection_mode="multi-row",
    )

    baris_dipilih = tabel.selection.rows
    if baris_dipilih:
        tab_status, tab_reset = st.tabs(["Ubah Status", "Reset Kata Sandi"])

        with tab_status:
            status_baru = st.selectbox(
                "Ubah status ke:",
                ["aktif", "pending", "non aktif"],
                filter_mode=None,
            )
            if st.button("Simpan", type="primary"):
                for i in baris_dipilih:
                    ubah_status_mahasiswa(daftar[i]["id"], status_baru)
                st.rerun()

        with tab_reset:
            with st.form("form_reset_sandi"):
                password_baru = st.text_input(
                    "Kata Sandi Baru (minimal 6 karakter)",
                    type="password",
                    required=True,
                )
                if st.form_submit_button("Reset Kata Sandi", type="primary"):
                    try:
                        for i in baris_dipilih:
                            reset_password_mahasiswa(daftar[i]["id"], password_baru)
                        st.success("Kata sandi mahasiswa terpilih berhasil direset!")
                    except Exception as exc:
                        st.error(f"Gagal reset kata sandi: {exc}")