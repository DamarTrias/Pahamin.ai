import streamlit as st
from core.auth import (
    ambil_daftar_mahasiswa,
    hapus_mahasiswa,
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

    # Pencarian nama atau email
    kata_cari = st.text_input(
        "Cari nama atau email mahasiswa",
        placeholder="Contoh: damar atau email@example.com",
    ).strip().lower()

    # Filter berdasarkan status
    pilihan_status = st.selectbox(
        "Filter status",
        ["Semua", "aktif", "pending", "non aktif"],
        filter_mode=None,
    )

    # Siapkan daftar yang akan ditampilkan
    daftar_tampil = []

    for mahasiswa in daftar:
        nama = str(mahasiswa.get("name", ""))
        email = str(mahasiswa.get("email", ""))
        status = str(mahasiswa.get("status", "pending"))

        cocok_pencarian = (
            kata_cari == ""
            or kata_cari in nama.lower()
            or kata_cari in email.lower()
        )

        cocok_status = (
            pilihan_status == "Semua"
            or status == pilihan_status
        )

        if cocok_pencarian and cocok_status:
            daftar_tampil.append(mahasiswa)

    if not daftar_tampil:
        st.info("Tidak ada mahasiswa yang cocok dengan pencarian atau filter.")
        return

    # Tampilkan hasil filter
    tabel = st.dataframe(
        daftar_tampil,
        column_order=("name", "email", "status"),
        column_config={
            "name": "Nama Mahasiswa",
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
            "Ubah status mahasiswa terpilih menjadi",
            ["aktif", "pending", "non aktif"],
            filter_mode=None,
        )

        yakin_nonaktif = True

        if status_baru == "non aktif":
            yakin_nonaktif = st.checkbox(
                "Saya yakin ingin menonaktifkan mahasiswa terpilih."
            )

        if st.button(
            "Simpan perubahan status",
            type="primary",
            disabled=not yakin_nonaktif,
        ):
            try:
                for indeks in baris_dipilih:
                    mahasiswa = daftar_tampil[indeks]

                    ubah_status_mahasiswa(
                        mahasiswa["id"],
                        status_baru,
                        email_tujuan=mahasiswa.get("email", ""),
                        nama=mahasiswa.get("name", "Mahasiswa"),
                    )

                st.success("Status mahasiswa berhasil diperbarui.")
                st.rerun()

            except Exception as exc:
                st.error(f"Gagal mengubah status mahasiswa: {exc}")

        st.divider()
        yakin = st.checkbox("Saya yakin ingin menghapus akun mahasiswa terpilih secara permanen.")
        if st.button("Hapus Akun Terpilih", icon=":material/delete:", disabled=not yakin):
            try:
                for indeks in baris_dipilih:
                    hapus_mahasiswa(daftar_tampil[indeks]["id"])
                st.success("Akun mahasiswa terpilih berhasil dihapus.")
                st.rerun()
            except Exception as exc:
                st.error(f"Gagal menghapus akun: {exc}")