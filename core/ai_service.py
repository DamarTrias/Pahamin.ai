import json
import streamlit as st
from core.client import get_llm, get_supabase
from core.document import ambil_materi


# 1. Jawab pertanyaan chatbot berdasarkan materi kuliah
def jawab_chat(pertanyaan: str, document_id=None):
    materi = ambil_materi(document_id=document_id, pertanyaan=pertanyaan)
    if not materi:
        return "Maaf, informasi tersebut tidak tersedia dalam dokumen materi Anda."

    prompt = (
        "Kamu adalah asisten akademik berbasis dokumen materi kuliah.\n"
        "Aturan wajib:\n"
        "1. Jawab HANYA berdasarkan potongan materi di bawah ini. Dilarang menjawab memakai pengetahuan umum di luar materi.\n"
        "2. Jika pertanyaan tidak berhubungan atau jawabannya tidak ditemukan pada materi di bawah, jawab persis: "
        "'Maaf, informasi tersebut tidak tersedia dalam dokumen materi Anda.'\n"
        "3. Selalu sertakan sitasi persis sesuai label sumber di dalam kurung (misal nama file dan halaman/slide-nya).\n"
        "4. Jangan gunakan tag HTML seperti <br> di dalam jawaban atau tabel Markdown.\n\n"
        f"Materi:\n{materi}\n\n"
        f"Pertanyaan: {pertanyaan}"
    )

    respon = get_llm().invoke(prompt)
    hasil = str(respon.content).replace("<br>", "; ").replace("<br/>", "; ")
    return hasil
def validasi_soal(data, tipe: str, jumlah: int):
    daftar_soal = data.get("daftar_soal")

    # 1. Cek apakah daftar soal ada dan jumlahnya sesuai
    if not isinstance(daftar_soal, list) or len(daftar_soal) != jumlah:
        raise ValueError(f"Jumlah soal dari AI harus tepat {jumlah} soal.")

    hasil_bersih = []
    huruf_wajib = ["A", "B", "C", "D"]

    # 2. Cek isi tiap soal satu per satu
    for nomor, soal in enumerate(daftar_soal, start=1):
        if not isinstance(soal, dict):
            raise ValueError(f"Format soal nomor {nomor} tidak valid.")

        tanya = str(soal.get("tanya", "")).strip()
        kunci = str(soal.get("kunci", "")).strip()

        if tanya == "" or kunci == "":
            raise ValueError(f"Pertanyaan atau kunci soal nomor {nomor} masih kosong.")

        if tipe == "Pilihan Ganda":
            opsi = soal.get("opsi")

            # Cek opsi harus berjumlah 4
            if not isinstance(opsi, list) or len(opsi) != 4:
                raise ValueError(f"Soal nomor {nomor} harus memiliki 4 opsi jawaban.")

            opsi_bersih = []
            for i in range(4):
                teks_opsi = str(opsi[i]).strip()
                huruf = huruf_wajib[i]

                # Cek urutan awal opsi: harus A., B., C., D. (atau pakai kurung tutup)
                if not teks_opsi.upper().startswith((f"{huruf}.", f"{huruf})")):
                    raise ValueError(f"Opsi soal nomor {nomor} harus urut A, B, C, D.")

                # Cek jangan sampai hanya huruf "A." tanpa teks jawaban
                if len(teks_opsi) <= 2:
                    raise ValueError(f"Isi opsi {huruf} pada soal nomor {nomor} kosong.")

                opsi_bersih.append(teks_opsi)

            # Bersihkan kunci (misal "a." jadi "A") lalu cek harus A/B/C/D
            kunci_huruf = kunci.upper().rstrip(".)").strip()
            if kunci_huruf not in huruf_wajib:
                raise ValueError(f"Kunci soal nomor {nomor} harus A, B, C, atau D.")

            hasil_bersih.append({
                "tanya": tanya,
                "opsi": opsi_bersih,
                "kunci": kunci_huruf,
            })
        else:
            hasil_bersih.append({
                "tanya": tanya,
                "kunci": kunci,
            })

    return hasil_bersih

# 2. Buat soal latihan (output JSON untuk ui/quiz.py)
def buat_soal(tipe: str, jumlah: int, document_id=None):
    materi = ambil_materi(document_id=document_id)
    if not materi:
        raise ValueError("Belum ada materi kuliah. Silakan unggah dokumen terlebih dahulu.")

    if tipe == "Esai":
        prompt = (
            f"Buatkan tepat {jumlah} soal esai (tanpa pilihan ganda) dari materi berikut dalam format JSON "
            '{"daftar_soal": [{"tanya": "Pertanyaan esai...", "kunci": "Jawaban ringkas..."}]}:\n\n'
            f"{materi}"
        )
    else:
        prompt = (
            f"Buatkan tepat {jumlah} soal pilihan ganda (4 opsi urut A, B, C, D, kunci hanya 1 huruf A/B/C/D) "
            'dari materi berikut dalam format JSON '
            '{"daftar_soal": [{"tanya": "...", "opsi": ["A. ...", "B. ...", "C. ...", "D. ..."], "kunci": "A"}]}:\n\n'
            f"{materi}"
        )

    respon = get_llm().invoke(prompt, response_format={"type": "json_object"})

    try:
        data = json.loads(str(respon.content))
    except json.JSONDecodeError:
        raise ValueError("AI mengembalikan format JSON yang rusak. Silakan coba lagi.")

    return validasi_soal(data, tipe, jumlah)

def nilai_esai(pertanyaan: str, kunci: str, jawaban_user: str):
    jawaban_bersih = str(jawaban_user or "").strip()

    # Jika mahasiswa belum mengisi jawaban, tidak perlu panggil AI
    if jawaban_bersih == "":
        return {
            "skor": 0,
            "kategori": "Belum Dijawab",
            "penjelasan": "Anda belum menulis jawaban untuk soal ini.",
        }

    prompt = (
        "Kamu adalah dosen penilai kuis akademik. "
        "Bandingkan jawaban mahasiswa dengan kunci jawaban, lalu nilai secara objektif.\n"
        "Berikan penilaian dalam format JSON seperti ini:\n"
        '{"skor": 80, "kategori": "Kurang Lengkap", '
        '"penjelasan": "Sudah menyebutkan inti jawaban, tetapi belum menjelaskan contohnya."}\n\n'
        "Aturan kategori:\n"
        "- Skor 80 sampai 100 -> Benar\n"
        "- Skor 50 sampai 79 -> Kurang Lengkap\n"
        "- Skor 0 sampai 49 -> Salah\n\n"
        f"Pertanyaan: {pertanyaan}\n"
        f"Kunci Jawaban: {kunci}\n"
        f"Jawaban Mahasiswa: {jawaban_bersih}"
    )

    respon = get_llm().invoke(prompt, response_format={"type": "json_object"})

    try:
        data = json.loads(str(respon.content))
    except json.JSONDecodeError:
        raise ValueError("AI gagal membaca hasil penilaian esai.")

    # Pastikan skor berupa angka antara 0 sampai 100
    try:
        skor = int(float(data.get("skor", 0)))
    except (ValueError, TypeError):
        skor = 0

    if skor < 0:
        skor = 0
    if skor > 100:
        skor = 100

    # Pastikan kategori selalu konsisten dengan skor
    if skor >= 80:
        kategori = "Benar"
    elif skor >= 50:
        kategori = "Kurang Lengkap"
    else:
        kategori = "Salah"

    penjelasan = str(data.get("penjelasan", "")).strip()
    if penjelasan == "":
        penjelasan = "Tidak ada catatan tambahan dari penilai."

    return {
        "skor": skor,
        "kategori": kategori,
        "penjelasan": penjelasan,
    }

# 3. Buat flashcard (output JSON untuk ui/flashcard.py)
def buat_flashcard(jumlah: int, document_id=None):
    materi = ambil_materi(document_id=document_id)
    if not materi:
        raise ValueError("Belum ada materi kuliah. Silakan unggah dokumen terlebih dahulu.")

    prompt = (
        f"Buatkan {jumlah} kartu flashcard dari materi berikut dalam format JSON "
        '{"daftar_kartu": [{"tanya": "...", "jawab": "..."}]}:\n\n'
        f"{materi}"
    )
    respon = get_llm().invoke(prompt, response_format={"type": "json_object"})
    data = json.loads(str(respon.content))
    return data.get("daftar_kartu", [])

# 4. Riwayat Chat Multi-Sesi (seperti sidebar ChatGPT, terpisah per user via RLS)
def buat_sesi_chat(judul_awal: str):
    user_id = st.session_state.get("auth_user_id")
    if not user_id:
        return None
    teks = judul_awal.strip().replace("\n", " ")
    if len(teks) > 35:
        judul = teks[:35] + "..."
    else:
        judul = teks
    if not judul:
        judul = "Percakapan Baru"

    hasil = get_supabase().table("chat_sessions").insert({
        "user_id": user_id,
        "title": judul,
    }).execute()
    if hasil.data:
        return hasil.data[0]["id"]
    return None


def ambil_daftar_sesi_chat():
    user_id = st.session_state.get("auth_user_id")
    if not user_id:
        return []
    hasil = (
        get_supabase()
        .table("chat_sessions")
        .select("id, title")
        .eq("user_id", user_id)
        .order("created_at", desc=True)
        .limit(20)
        .execute()
    )
    if hasil.data:
        return hasil.data
    return []


def ambil_pesan_sesi(session_id: str):
    user_id = st.session_state.get("auth_user_id")
    if not user_id or not session_id:
        return []
    hasil = (
        get_supabase()
        .table("chat_messages")
        .select("role, content")
        .eq("session_id", session_id)
        .eq("user_id", user_id)
        .order("created_at", desc=False)
        .execute()
    )
    if hasil.data:
        return hasil.data
    return []


def simpan_pesan_chat(session_id: str, role: str, content: str):
    user_id = st.session_state.get("auth_user_id")
    if not user_id or not session_id:
        return
    get_supabase().table("chat_messages").insert({
        "session_id": session_id,
        "user_id": user_id,
        "role": role,
        "content": content,
    }).execute()


def hapus_sesi_chat(session_id: str):
    user_id = st.session_state.get("auth_user_id")
    if not user_id or not session_id:
        return
    get_supabase().table("chat_sessions").delete().eq("id", session_id).eq("user_id", user_id).execute()