import streamlit as st
from core.ai_service import (
    buat_sesi_chat,
    hapus_sesi_chat,
    jawab_chat,
    simpan_pesan_chat,
)
from core.document import ambil_semua_dokumen


def render_chatbot():
    st.title("Chatbot & Sitasi")

    # 1. Pilihan dokumen sumber materi + tombol hapus sesi chat aktif
    daftar_dokumen = ambil_semua_dokumen()
    peta_dokumen = {"Semua Materi": None}
    for doc in daftar_dokumen:
        peta_dokumen[doc["name"]] = doc["id"]

    session_id = st.session_state.get("chat_session_id")
    col_materi, col_hapus = st.columns([4, 1], vertical_alignment="bottom")
    with col_materi:
        sumber = st.selectbox("Pilih Materi:", list(peta_dokumen.keys()), filter_mode=None)
    with col_hapus:
        if st.button("Hapus Chat", icon=":material/delete:", disabled=(session_id is None), width="stretch"):
            hapus_sesi_chat(session_id)
            st.session_state["chat_session_id"] = None
            st.session_state["messages"] = []
            st.rerun()

    doc_id = peta_dokumen[sumber]

    # 2. Siapkan daftar pesan di layar
    if "messages" not in st.session_state:
        st.session_state["messages"] = []

    if not st.session_state["messages"]:
        st.info("Mulai percakapan baru atau pilih riwayat chat di sidebar kiri.")

    for msg in st.session_state["messages"]:
        with st.chat_message(msg["role"]):
            st.write(msg["content"])

    # 3. Terima pertanyaan baru, buat sesi jika perlu, lalu simpan ke database
    prompt = st.chat_input("Ketik pertanyaan materi kuliah Anda di sini...")
    if prompt:
        sesi_baru = False
        if not session_id:
            session_id = buat_sesi_chat(prompt)
            st.session_state["chat_session_id"] = session_id
            sesi_baru = True

        st.session_state["messages"].append({"role": "user", "content": prompt})
        simpan_pesan_chat(session_id, "user", prompt)
        with st.chat_message("user"):
            st.write(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Sedang menyusun jawaban..."):
                try:
                    jawaban = jawab_chat(prompt, document_id=doc_id)
                except Exception as exc:
                    jawaban = f"Maaf, terjadi kendala: {exc}"
                st.write(jawaban)

        st.session_state["messages"].append({"role": "assistant", "content": jawaban})
        simpan_pesan_chat(session_id, "assistant", jawaban)

        # Refresh agar judul chat baru langsung muncul di sidebar
        if sesi_baru:
            st.rerun()