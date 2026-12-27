import streamlit as st
from core.ai_service import buat_flashcard
from core.document import ambil_semua_dokumen


def render_flashcard():
    st.title("Flashcard Pintar")
    st.caption("Klik tombol Balik Kartu untuk melihat jawaban, lalu lanjut ke kartu berikutnya.")

    daftar_dokumen = ambil_semua_dokumen()
    if not daftar_dokumen:
        st.info("Unggah minimal 1 dokumen di menu Dokumen Kuliah terlebih dahulu.")
        return

    peta_dokumen = {"Semua Materi": None}
    for doc in daftar_dokumen:
        peta_dokumen[doc["name"]] = doc["id"]

    col_sumber, col_jumlah = st.columns([3, 1])
    with col_sumber:
        sumber = st.selectbox("Sumber Materi", list(peta_dokumen.keys()), filter_mode=None)
    with col_jumlah:
        jumlah = st.number_input("Jumlah Kartu", min_value=1, max_value=10, value=5, step=1)

    if st.button("Buat Flashcard", type="primary"):
        with st.spinner("Sedang membuat kartu belajar..."):
            try:
                doc_id = peta_dokumen[sumber]
                st.session_state["kartu_list"] = buat_flashcard(int(jumlah), document_id=doc_id)
                st.session_state["kartu_idx"] = 0
                st.session_state["kartu_dibalik"] = False
            except Exception as exc:
                st.error(f"Gagal membuat flashcard: {exc}")

    kartu_list = st.session_state.get("kartu_list", [])
    if not kartu_list:
        return

    idx = st.session_state.get("kartu_idx", 0)
    dibalik = st.session_state.get("kartu_dibalik", False)
    kartu = kartu_list[idx]

    st.divider()
    st.caption(f"Kartu {idx + 1} dari {len(kartu_list)}")
    st.progress((idx + 1) / len(kartu_list))

    # Tampilkan 1 kartu yang bisa dibalik (Depan = Pertanyaan, Belakang = Jawaban)
    with st.container(border=True, height=240, vertical_alignment="center"):
        if not dibalik:
            st.markdown(":blue-badge[PERTANYAAN]")
            st.markdown(f"#### {kartu['tanya']}")
        else:
            st.markdown(":green-badge[JAWABAN]")
            st.markdown(f"#### {kartu['jawab']}")

    col_prev, col_flip, col_next = st.columns(3)
    with col_prev:
        if st.button("Sebelumnya", width="stretch", disabled=(idx == 0)):
            st.session_state["kartu_idx"] = idx - 1
            st.session_state["kartu_dibalik"] = False
            st.rerun()
    with col_flip:
        if st.button("Balik Kartu", type="primary", width="stretch"):
            st.session_state["kartu_dibalik"] = not dibalik
            st.rerun()
    with col_next:
        if st.button("Selanjutnya", width="stretch", disabled=(idx == len(kartu_list) - 1)):
            st.session_state["kartu_idx"] = idx + 1
            st.session_state["kartu_dibalik"] = False
            st.rerun()