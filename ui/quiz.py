import streamlit as st
from core.ai_service import buat_soal,nilai_esai
from core.document import ambil_semua_dokumen


def render_quiz():
    st.title("Generatif Soal")
    st.caption("Pilih materi kuliah dan uji pemahaman Anda dengan kuis otomatis.")

    daftar_dokumen = ambil_semua_dokumen()
    if not daftar_dokumen:
        st.info("Unggah minimal 1 dokumen di menu Dokumen Kuliah terlebih dahulu.")
        return

    peta_dokumen = {"Semua Materi": None}
    for doc in daftar_dokumen:
        peta_dokumen[doc["name"]] = doc["id"]

    sumber = st.selectbox("Pilih Sumber Materi:", list(peta_dokumen.keys()), filter_mode=None)
    doc_id = peta_dokumen[sumber]

    col_tipe, col_jumlah = st.columns(2)
    with col_tipe:
        tipe = st.segmented_control("Tipe Soal", ["Pilihan Ganda", "Esai"], default="Pilihan Ganda")
        if not tipe:
            tipe = "Pilihan Ganda"
    with col_jumlah:
        jumlah = st.number_input("Jumlah Soal", min_value=1, max_value=10, value=3, step=1)

    if st.button("Buat Kuis", type="primary"):
        with st.spinner("Sedang membuat soal dari materi..."):
            try:
                st.session_state["soal_list"] = buat_soal(tipe, int(jumlah), document_id=doc_id)
                st.session_state["quiz_tipe"] = tipe
                st.session_state["quiz_versi"] = st.session_state.get("quiz_versi", 0) + 1
            except Exception as exc:
                st.error(f"Gagal membuat soal: {exc}")

    soal_list = st.session_state.get("soal_list", [])
    if not soal_list:
        return

    quiz_tipe = st.session_state.get("quiz_tipe", "Pilihan Ganda")
    versi = st.session_state.get("quiz_versi", 0)
    st.divider()

    with st.form("form_quiz"):
        jawaban_user = {}
        for index, item in enumerate(soal_list):
            st.markdown(f"**{index + 1}. {item['tanya']}**")
            if quiz_tipe == "Pilihan Ganda" and item.get("opsi"):
                jawaban_user[index] = st.radio(
                    f"Opsi soal {index + 1}",
                    item["opsi"],
                    index=None,
                    key=f"q_{versi}_{index}",
                    label_visibility="collapsed",
                )
            else:
                jawaban_user[index] = st.text_area(
                    f"Jawaban soal {index + 1}",
                    key=f"q_{versi}_{index}",
                    label_visibility="collapsed",
                    placeholder="Tulis jawaban esai Anda di sini...",
                )
            st.write("")

        cek = st.form_submit_button("Cek Jawaban", type="primary")

        if cek:
            if quiz_tipe == "Pilihan Ganda":
                skor_benar = 0
                total_pg = 0

            for index, item in enumerate(soal_list):
                kunci = str(item.get("kunci", "")).strip()
                jawaban = jawaban_user.get(index)

                if item.get("opsi"):
                    total_pg = total_pg + 1
                    if jawaban and str(jawaban).strip().upper().startswith(kunci.upper()):
                        skor_benar = skor_benar + 1

                with st.expander(f"Kunci Soal {index + 1}"):
                    st.write(f"**Kunci Jawaban:** {kunci}")

            if total_pg > 0:
                nilai = (skor_benar / total_pg) * 100
                st.success(f"Nilai Pilihan Ganda: {skor_benar} dari {total_pg} benar ({nilai:.0f}%).")

        else:
            total_skor_esai = 0
            jumlah_esai = len(soal_list)

            with st.spinner("Sedang menilai jawaban esai..."):
                for index, item in enumerate(soal_list):
                    tanya = item["tanya"]
                    kunci = str(item.get("kunci", "")).strip()
                    jawaban = jawaban_user.get(index, "")

                    try:
                        hasil = nilai_esai(tanya, kunci, jawaban)
                    except Exception as exc:
                        hasil = {
                            "skor": 0,
                            "kategori": "Gagal Dinilai",
                            "penjelasan": f"Terjadi kendala saat menilai: {exc}",
                        }

                    total_skor_esai = total_skor_esai + hasil["skor"]

                    judul_expander = (
                        f"Soal {index + 1} — Skor: {hasil['skor']}/100 ({hasil['kategori']})"
                    )
                    with st.expander(judul_expander, expanded=True):
                        st.write(f"**Evaluasi:** {hasil['penjelasan']}")
                        st.write(f"**Kunci Jawaban:** {kunci}")

            if jumlah_esai > 0:
                rata_rata = total_skor_esai / jumlah_esai
                st.info(f"Rata-rata Skor Latihan Esai: {rata_rata:.0f} / 100 (bersifat umpan balik belajar).")
