import streamlit as st
from core.auth import (
    ambil_daftar_mahasiswa,
    is_admin,
    ubah_status_mahasiswa,
)


def render_admin():
    st.title("Admin Panel")
    st.caption("Pilih mahasiswa lewat kotak centang untuk mengubah status aksesnya.")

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
        status_baru = st.selectbox(
            "Ubah status ke:",
            ["aktif", "pending", "non aktif"],
            filter_mode=None,
        )
        if st.button("Simpan", type="primary"):
            for i in baris_dipilih:
                ubah_status_mahasiswa(daftar[i]["id"], status_baru)
            st.rerun()