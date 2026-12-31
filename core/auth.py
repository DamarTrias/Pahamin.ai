import smtplib
from email.message import EmailMessage
import streamlit as st
from core.client import get_supabase, get_supabase_admin
from core.config import SMTP_EMAIL, SMTP_PASSWORD



def nama_valid(nama: str) -> bool:
    kata_kata = nama.split()
    if not kata_kata:
        return False
    for kata in kata_kata:
        if not kata.isalpha():
            return False
    return True

def daftar_user(nama: str, email: str, password: str):
    nama = " ".join(nama.split())
    email = email.strip().lower()

    if not nama_valid(nama):
        raise Exception("Nama lengkap hanya boleh berisi huruf dan spasi.")

    supabase = get_supabase()
    res = supabase.auth.sign_up({"email": email, "password": password})

    role = "mahasiswa"
    status = "pending"

    get_supabase_admin().table("profiles").upsert({
        "id": res.user.id,
        "name": nama,
        "email": email,
        "role": role,
        "status": status,
    }).execute()

    if res.session is not None:
        supabase.auth.sign_out()
    return role


def login_user(email: str, password: str):
    email = email.strip().lower()
    supabase = get_supabase()

    res = supabase.auth.sign_in_with_password({"email": email, "password": password})
    cek = supabase.table("profiles").select("name, role, status").eq("id", res.user.id).execute()

    nama = "Pengguna"
    role = "mahasiswa"
    status = "pending"
    if cek.data:
        if cek.data[0].get("name"):
            nama = cek.data[0]["name"]
        role = cek.data[0].get("role", "mahasiswa")
        status = cek.data[0].get("status", "pending")

    if role == "mahasiswa" and status != "aktif":
        supabase.auth.sign_out()
        if status == "non aktif":
            raise Exception("Akun Anda telah dinonaktifkan. Silakan hubungi Admin.")
        raise Exception(f"Akun Anda masih berstatus '{status}'. Persetujuan Admin diproses maksimal 1x24 jam.")

    st.session_state["auth_user_id"] = res.user.id
    st.session_state["auth_user_email"] = res.user.email
    st.session_state["auth_user_name"] = nama
    st.session_state["auth_role"] = role


def logout_user():
    get_supabase().auth.sign_out()
    st.session_state.clear()
    st.rerun()


def is_admin():
    return st.session_state.get("auth_role") == "admin"


def ambil_daftar_mahasiswa():
    if not is_admin():
        raise Exception("Hanya Admin yang boleh melihat daftar mahasiswa.")
    hasil = get_supabase_admin().table("profiles").select("*").eq("role", "mahasiswa").execute()
    if hasil.data:
        return hasil.data
    return []


def ubah_status_mahasiswa(user_id: str, status_baru: str, email_tujuan: str = "", nama: str = "Mahasiswa"):
    if not is_admin():
        raise Exception("Hanya Admin yang boleh mengubah status mahasiswa.")
    get_supabase_admin().table("profiles").update({"status": status_baru}).eq("id", user_id).execute()

    if status_baru == "aktif" and email_tujuan:
        kirim_email_acc(email_tujuan, nama)


# Dipanggil di setiap halaman: jika admin mengubah status mahasiswa menjadi
# pending atau non aktif saat ia sedang login, ia otomatis dikeluarkan
def cek_status_masih_aktif():
    if is_admin():
        return
    user_id = st.session_state.get("auth_user_id")
    hasil = get_supabase().table("profiles").select("status").eq("id", user_id).execute()
    if hasil.data and hasil.data[0].get("status") == "aktif":
        return
    get_supabase().auth.sign_out()
    st.session_state.clear()
    st.error("Akun Anda sudah tidak aktif. Silakan hubungi Admin, lalu muat ulang halaman.")
    st.stop()


def kirim_otp_reset(email: str):
    email = email.strip().lower()
    if not email:
        raise ValueError("Masukkan alamat email Anda.")
    get_supabase().auth.reset_password_for_email(email)


def reset_sandi_dengan_otp(email: str, otp: str, password_baru: str):
    email = email.strip().lower()
    otp = otp.strip()
    if not otp:
        raise ValueError("Masukkan kode OTP dari email Anda.")
    if not password_baru or len(password_baru) < 6:
        raise ValueError("Kata sandi baru minimal 6 karakter.")

    supabase = get_supabase()
    supabase.auth.verify_otp({
        "email": email,
        "token": otp,
        "type": "recovery",
    })
    supabase.auth.update_user({"password": password_baru})
    supabase.auth.sign_out()

def kirim_email_acc(email_tujuan: str, nama: str):
    if not SMTP_EMAIL or not SMTP_PASSWORD:
        return False

    pesan = EmailMessage()
    pesan["Subject"] = "Akun Portal RAG Akademik Anda Telah Disetujui"
    pesan["From"] = SMTP_EMAIL
    pesan["To"] = email_tujuan
    pesan.set_content(
        f"Halo {nama},\n\n"
        "Akun Portal RAG Akademik Anda telah disetujui oleh Admin dan sekarang berstatus AKTIF.\n"
        "Silakan masuk menggunakan email dan kata sandi yang sudah Anda daftarkan.\n\n"
        "Terima kasih."
    )

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(SMTP_EMAIL, SMTP_PASSWORD)
        server.send_message(pesan)
    return True


def hapus_mahasiswa(user_id: str):
    if not is_admin():
        raise Exception("Hanya Admin yang boleh menghapus akun mahasiswa.")
    admin_client = get_supabase_admin()
    admin_client.table("profiles").delete().eq("id", user_id).execute()
    admin_client.auth.admin.delete_user(user_id)