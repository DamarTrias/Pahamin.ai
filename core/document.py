import io
import time
import docx
import pymupdf
from core import config
import streamlit as st
from PIL import Image
from pptx import Presentation
from langchain_text_splitters import RecursiveCharacterTextSplitter
from core.client import get_embed, get_supabase, get_vision


# 1. Ambil daftar dokumen milik user yang sedang login
def ambil_semua_dokumen():
    user_id = st.session_state.get("auth_user_id")
    hasil = (
        get_supabase()
        .table("documents")
        .select("*")
        .eq("user_id", user_id)
        .order("created_at", desc=True)
        .execute()
    )
    if hasil.data:
        return hasil.data
    return []


# 2. Ambil potongan teks materi milik user untuk bahan jawaban AI
#    - Jika ada pertanyaan: cari 5 potongan yang paling mirip (pencarian vektor)
#    - Jika tidak ada pertanyaan (soal & flashcard): ambil 15 potongan pertama
def ambil_materi(document_id=None, pertanyaan=None):
    if pertanyaan:
        hasil = cari_materi_mirip(pertanyaan, document_id)
    else:
        hasil = ambil_materi_biasa(document_id)

    materi = ""
    for item in hasil:
        tambahan = f"({item['citation']}): {item['content']}\n"
        if len(materi) + len(tambahan) > 10000:
            break
        materi += tambahan
    return materi


def ambil_materi_biasa(document_id=None):
    user_id = st.session_state.get("auth_user_id")
    query = get_supabase().table("chunks").select("content, citation").eq("user_id", user_id)
    if document_id is not None:
        query = query.eq("document_id", document_id)
    
    # Ambil semua potongan dulu (tanpa limit) lalu pilih sampel merata
    hasil = query.execute()
    
    if not hasil.data:
        return []
    
    total_chunks = len(hasil.data)
    
    # Jika potongan sedikit (kurang dari 15), ambil semua
    if total_chunks <= 15:
        return hasil.data
    
    # Jika banyak, ambil 15 sampel yang tersebar dari awal, tengah, dan akhir
    # Strategi: bagi menjadi 15 bagian, ambil 1 potongan dari tiap bagian
    langkah = total_chunks / 15
    indeks_terpilih = []
    
    for i in range(15):
        posisi = int(i * langkah)
        indeks_terpilih.append(posisi)
    
    sampel_merata = []
    for idx in indeks_terpilih:
        sampel_merata.append(hasil.data[idx])
    
    return sampel_merata


def cari_materi_mirip(pertanyaan, document_id=None):
    # Ubah pertanyaan menjadi vektor, lalu panggil fungsi match_chunks di Supabase
    vektor = get_embed().embed_query(pertanyaan)
    parameter = {
        "query_embedding": vektor,
        "match_count": 5,
        "match_threshold": 0.30,
    }
    if document_id is not None:
        parameter["filter_document_id"] = document_id

    hasil = get_supabase().rpc("match_chunks", parameter).execute()
    if hasil.data:
        return hasil.data
    return []


# 3. Baca teks & isi diagram dari gambar pakai Gemini Vision
def baca_gambar(data_gambar: bytes):
    try:
        gambar = Image.open(io.BytesIO(data_gambar))
    except Exception:
        return ""

    # Lewati ikon kecil di bawah 50 piksel supaya hemat kuota AI
    if gambar.width < 50 or gambar.height < 50:
        return ""
    if gambar.mode != "RGB":
        gambar = gambar.convert("RGB")

    # Jika model gagal membaca satu gambar (kuota habis, error API),
    # lewati gambar itu saja supaya unggahan dokumen tidak ikut gagal
    try:
        respon = get_vision().models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=[
                gambar,
                "Baca semua teks dan jelaskan isi gambar atau diagram ini secara ringkas dalam bahasa Indonesia.",
            ],
        )
    except Exception:
        return ""

    if respon.text:
        return respon.text.strip()
    return ""

def validasi_ukuran_file(uploaded_file, ukuran_maks_mb=None):
    if ukuran_maks_mb is None:
        ukuran_maks_mb = float(config.MAX_FILE_SIZE_MB)
    
    ukuran_bytes = len(uploaded_file.read())
    uploaded_file.seek(0)
    
    ukuran_mb = ukuran_bytes / (1024 * 1024)
    
    if ukuran_mb > ukuran_maks_mb:
        raise ValueError(
            f"Ukuran file terlalu besar ({ukuran_mb:.1f} MB). "
            f"Maksimal {ukuran_maks_mb} MB."
        )

# 4. Ekstrak teks dan gambar tertanam per halaman/slide sesuai format file
def ekstrak_teks(uploaded_file):
    uploaded_file.seek(0)
    data = uploaded_file.read()
    nama = uploaded_file.name.lower()
    daftar_bagian = []

    if nama.endswith(".pdf"):
        with pymupdf.open(stream=data, filetype="pdf") as pdf:
            for nomor, hal in enumerate(pdf, start=1):
                teks_hal = hal.get_text().strip()
                daftar_img = hal.get_images()
                isi = teks_hal

                if daftar_img:
                    for img in daftar_img:
                        data_img = pdf.extract_image(img[0])["image"]
                        ket = baca_gambar(data_img)
                        if ket:
                            isi += f"\n[Isi Gambar]: {ket}"
                elif not teks_hal:
                    # Jika halaman murni gambar/vektor tanpa tag gambar terpisah, potret 1 halaman
                    foto_hal = hal.get_pixmap().tobytes("png")
                    ket = baca_gambar(foto_hal)
                    if ket:
                        isi += f"\n[Isi Halaman Gambar]: {ket}"

                if isi.strip():
                    daftar_bagian.append({"label": f"Halaman {nomor}", "teks": isi.strip()})

                elif nama.endswith(".docx"):
                    dok = docx.Document(io.BytesIO(data))
                    isi = ""
                for p in dok.paragraphs:
                    isi += p.text + "\n"
                for tabel in dok.tables:
                    for baris in tabel.rows:
                        for sel in baris.cells:
                            isi += sel.text + "\n"
                for rel in dok.part.rels.values():
                    if "image" in rel.reltype:
                        ket = baca_gambar(rel.target_part.blob)
                        if ket:
                            isi += f"\n[Isi Gambar]: {ket}\n"

        if isi.strip():
            # Simulasi halaman: setiap ~3000 karakter = 1 halaman
            karakter_per_halaman = 3000
            total_karakter = len(isi)
            jumlah_halaman = max(1, (total_karakter + karakter_per_halaman - 1) // karakter_per_halaman)

            for nomor_hal in range(1, jumlah_halaman + 1):
                awal = (nomor_hal - 1) * karakter_per_halaman
                akhir = nomor_hal * karakter_per_halaman
                potongan_hal = isi[awal:akhir].strip()

                if potongan_hal:
                    daftar_bagian.append({
                        "label": f"Halaman {nomor_hal}",
                        "teks": potongan_hal,
                    })

    elif nama.endswith(".pptx"):
        prs = Presentation(io.BytesIO(data))
        for nomor, slide in enumerate(prs.slides, start=1):
            isi = ""
            for shape in slide.shapes:
                if shape.has_text_frame:
                    isi += shape.text_frame.text + "\n"
                if hasattr(shape, "image"):
                    ket = baca_gambar(shape.image.blob)
                    if ket:
                        isi += f"\n[Isi Gambar]: {ket}\n"
            if isi.strip():
                daftar_bagian.append({"label": f"Slide {nomor}", "teks": isi.strip()})

    elif nama.endswith((".png", ".jpg", ".jpeg")):
        ket = baca_gambar(data)
        if ket.strip():
            daftar_bagian.append({"label": "Gambar", "teks": ket.strip()})

        else:
            isi = data.decode("utf-8", errors="ignore").strip()
            if isi:
            # Simulasi halaman untuk TXT: setiap ~3000 karakter = 1 halaman
                karakter_per_halaman = 3000
                total_karakter = len(isi)
                jumlah_halaman = max(1, (total_karakter + karakter_per_halaman - 1) // karakter_per_halaman)

                for nomor_hal in range(1, jumlah_halaman + 1):
                    awal = (nomor_hal - 1) * karakter_per_halaman
                    akhir = nomor_hal * karakter_per_halaman
                    potongan_hal = isi[awal:akhir].strip()

                    if potongan_hal:
                        daftar_bagian.append({
                            "label": f"Halaman {nomor_hal}",
                         "teks": potongan_hal,
                    })

    return daftar_bagian


def _tunggu_retry(exc, percobaan):
    pesan = str(exc)
    if "429" not in pesan and "RESOURCE_EXHAUSTED" not in pesan.upper():
        raise exc
    if percobaan >= 5:
        raise exc
    # kuota free tier embedding: 100 request/menit -> tunggu sampai window reset
    jeda = 25
    for token in str(exc).replace("'", " ").replace('"', " ").split():
        token = token.strip("s,.;")
        try:
            nilai = float(token)
        except ValueError:
            continue
        if 5 <= nilai <= 120 and "." in token:
            jeda = int(nilai) + 2
            break
    time.sleep(jeda)


def embed_dengan_retry(chunks, ukuran_batch=20):
    embedder = get_embed()
    vectors = []
    total = (len(chunks) + ukuran_batch - 1) // ukuran_batch
    for nomor, awal in enumerate(range(0, len(chunks), ukuran_batch), start=1):
        batch = chunks[awal:awal + ukuran_batch]
        percobaan = 0
        while True:
            try:
                hasil = embedder.embed_documents(batch)
                vectors.extend(hasil)
                break
            except Exception as exc:
                percobaan += 1
                _tunggu_retry(exc, percobaan)
        # jeda antar batch agar tidak menembus limit per menit
        if nomor < total:
            time.sleep(2)
    return vectors


# 5. Simpan dokumen baru (ekstrak -> potong chunk -> embedding -> simpan DB)
def simpan_dokumen(uploaded_file):
    user_id = st.session_state["auth_user_id"]
    supabase = get_supabase()

    daftar_bagian = ekstrak_teks(uploaded_file)
    if not daftar_bagian:
        raise ValueError("Isi file kosong atau tidak dapat dibaca.")

    # chunk lebih besar agar jumlah request embedding lebih sedikit (hemat kuota)
    splitter = RecursiveCharacterTextSplitter(chunk_size=1500, chunk_overlap=100)
    chunks = []
    sitasi = []

    for bagian in daftar_bagian:
        potongan = splitter.split_text(bagian["teks"])
        for idx, isi in enumerate(potongan, start=1):
            chunks.append(isi)
            if len(potongan) > 1 and bagian["label"] in ("Dokumen", "Teks"):
                sitasi.append(f"{uploaded_file.name} - {bagian['label']} (Bagian {idx})")
            else:
                sitasi.append(f"{uploaded_file.name} - {bagian['label']}")

    vectors = embed_dengan_retry(chunks, ukuran_batch=20)

    doc = supabase.table("documents").insert({
        "user_id": user_id,
        "name": uploaded_file.name,
        "file_type": uploaded_file.name.split(".")[-1].lower(),
    }).execute()
    doc_id = doc.data[0]["id"]

    rows = []
    for i, isi in enumerate(chunks):
        rows.append({
            "document_id": doc_id,
            "user_id": user_id,
            "content": isi,
            "citation": sitasi[i],
            "embedding": vectors[i],
        })
    # simpan chunks per batch agar payload tidak terlalu besar
    for awal in range(0, len(rows), 100):
        supabase.table("chunks").insert(rows[awal:awal + 100]).execute()
    return len(chunks)


# 6. Hapus dokumen beserta chunk miliknya (khusus milik user yang login)
def hapus_dokumen(document_id):
    user_id = st.session_state["auth_user_id"]
    supabase = get_supabase()
    supabase.table("chunks").delete().eq("document_id", document_id).eq("user_id", user_id).execute()
    supabase.table("documents").delete().eq("id", document_id).eq("user_id", user_id).execute()