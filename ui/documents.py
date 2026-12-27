import time
import streamlit as st
from core.document import ambil_semua_dokumen, hapus_dokumen, simpan_dokumen


def render_documents():
    st.title("Dokumen Kuliah")
    st.caption("Unggah atau hapus modul kuliah Anda (terisolasi per akun dengan RLS).")

    # 1. Form unggah berkas resmi Streamlit (otomatis bersih setelah submit)
    with st.form("form_upload", clear_on_submit=True):
        daftar_upload = st.file_uploader(
            "Pilih berkas materi kuliah (PDF, DOCX, PPTX, Gambar, TXT):",
            type=["pdf", "docx", "pptx", "png", "jpg", "jpeg", "txt"],
            accept_multiple_files=True,
        )
        if st.form_submit_button("Simpan ke Database", type="primary"):
            if not daftar_upload:
                st.warning("Pilih minimal 1 file terlebih dahulu.")
            else:
                progres = st.progress(0)
                status = st.empty()
                total = len(daftar_upload)
                for idx, berkas in enumerate(daftar_upload, start=1):
                    status.info(f"Memproses ({idx}/{total}): {berkas.name} ...")
                    try:
                        total_chunks = simpan_dokumen(berkas)
                        st.success(f"Berkas '{berkas.name}' berhasil disimpan ({total_chunks} bagian).")
                    except Exception as exc:
                        st.error(f"Gagal memproses '{berkas.name}': {exc}")
                    progres.progress(idx / total)
                    # jeda antar file agar kuota embedding per menit tidak langsung habis
                    if idx < total:
                        time.sleep(5)
                status.empty()

    st.divider()
    st.subheader("Dokumen Materi Anda di Database")

    try:
        daftar_dokumen = ambil_semua_dokumen()
    except Exception as exc:
        st.error(f"Gagal memuat dokumen: {exc}")
        return

    if not daftar_dokumen:
        st.info("Belum ada dokumen yang diunggah untuk akun ini. Data Anda terisolasi dari mahasiswa lain.")
        return

    tabel_tampil = []
    for doc in daftar_dokumen:
        created_at = doc.get("created_at")
        if created_at:
            tanggal = str(created_at)[:19].replace("T", " ")
        else:
            tanggal = "-"

        tabel_tampil.append({
            "Nama Berkas": doc.get("name", "Tanpa Nama"),
            "Format": str(doc.get("file_type", "")).upper(),
            "Tanggal Upload": tanggal,
        })

    tabel = st.dataframe(
        tabel_tampil,
        width="stretch",
        hide_index=True,
        on_select="rerun",
        selection_mode="multi-row",
    )

    if tabel.selection.rows:
        if st.button("Hapus Dokumen Terpilih"):
            try:
                for i in tabel.selection.rows:
                    hapus_dokumen(daftar_dokumen[i]["id"])
                st.success("Dokumen terpilih berhasil dihapus.")
                st.rerun()
            except Exception as exc:
                st.error(f"Gagal menghapus dokumen: {exc}")
