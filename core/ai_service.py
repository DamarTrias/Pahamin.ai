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


# 2. Buat soal latihan (output JSON untuk ui/quiz.py)
def buat_soal(tipe: str, jumlah: int, document_id=None):
    materi = ambil_materi(document_id=document_id)
    if not materi:
        raise ValueError("Belum ada materi kuliah. Silakan unggah dokumen terlebih dahulu.")

    if tipe == "Esai":
        prompt = (
            f"Buatkan {jumlah} soal esai (tanpa pilihan ganda) dari materi berikut dalam format JSON "
            '{"daftar_soal": [{"tanya": "Pertanyaan esai...", "kunci": "Jawaban ringkas..."}]}:\n\n'
            f"{materi}"
        )
    else:
        prompt = (
            f"Buatkan {jumlah} soal pilihan ganda (4 opsi A, B, C, D) dari materi berikut dalam format JSON "
            '{"daftar_soal": [{"tanya": "...", "opsi": ["A. ...", "B. ...", "C. ...", "D. ..."], "kunci": "A"}]}:\n\n'
            f"{materi}"
        )

    respon = get_llm().invoke(prompt, response_format={"type": "json_object"})
    data = json.loads(str(respon.content))
    return data.get("daftar_soal", [])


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