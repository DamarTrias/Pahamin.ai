import streamlit as st
from core.config import EMBEDDING_MODEL, LLM_MODEL
from core.document import ambil_semua_dokumen, hapus_dokumen


def render_dashboard():
    st.title("Dashboard Akademik")
    st.write("")

    try:
        data_dokumen = ambil_semua_dokumen()
    except Exception as exc:
        st.error(f"Gagal terhubung ke database: {exc}")
        data_dokumen = []

    total_dokumen = len(data_dokumen)
    if LLM_MODEL:
        nama_llm = LLM_MODEL.split("/")[-1]
    else:
        nama_llm = "Groq"

    if EMBEDDING_MODEL:
        nama_embed = EMBEDDING_MODEL.replace("models/", "")
    else:
        nama_embed = "gemini-embedding-001"

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric(label="Total Dokumen", value=f"{total_dokumen}", delta="Di Database", border=True)
    with col2:
        st.metric(label="Vector Database", value="Supabase", delta="pgvector", border=True)
    with col3:
        st.metric(label="Model AI", value=nama_llm, delta="Groq API", border=True)
    with col4:
        st.metric(label="Model Embedding", value="Gemini", delta=nama_embed, border=True)

    st.divider()
    st.subheader("📄 Dokumen Materi yang Tersimpan")

    if total_dokumen > 0:
        tabel_tampil = []
        for doc in data_dokumen:
            created_at = doc.get("created_at")
            if created_at:
                tanggal = str(created_at)[:10]
            else:
                tanggal = "-"

            tabel_tampil.append({
                "Nama Berkas": doc.get("name", "Tanpa Nama"),
                "Tipe Format": str(doc.get("file_type", "-")).upper(),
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
            if st.button("Hapus Materi Terpilih", icon=":material/delete:"):
                try:
                    for i in tabel.selection.rows:
                        hapus_dokumen(data_dokumen[i]["id"])
                    st.success("Materi terpilih berhasil dihapus.")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Gagal menghapus materi: {exc}")
    else:
        st.info(
            "Belum ada dokumen materi di database. Silakan unggah di menu 'Dokumen Kuliah'.",
            icon=":material/warning:",
        )
