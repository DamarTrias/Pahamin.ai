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

# 4. Ekstrak teks dan gambar tertanam per halaman/slide sesuai format file
def ekstrak_teks(uploaded_file):
    uploaded_file.seek(0)
    data = uploaded_file.read()
    nama = uploaded_file.name.lower()
    daftar_bagian = []

    # PDF: gunakan nomor halaman asli
    if nama.endswith(".pdf"):
        with pymupdf.open(stream=data, filetype="pdf") as pdf:
            for nomor, halaman in enumerate(pdf, start=1):
                isi = halaman.get_text().strip()

    # Panggil Vision hanya untuk halaman yang teksnya kosong
                if not isi:
                    for gambar in halaman.get_images():
                        data_gambar = pdf.extract_image(gambar[0])["image"]
                        keterangan = baca_gambar(data_gambar)

                        if keterangan:
                            isi += f"\n[Isi Gambar]: {keterangan}"

                if isi.strip():
                    daftar_bagian.append({
                        "label": f"Halaman {nomor}",
                        "teks": isi.strip(),
                    })

    # DOCX: nomor halaman disimulasikan, bukan nomor halaman asli
    elif nama.endswith(".docx"):
        dokumen = docx.Document(io.BytesIO(data))
        isi = ""

        for paragraf in dokumen.paragraphs:
            isi += paragraf.text + "\n"

        for tabel in dokumen.tables:
            for baris in tabel.rows:
                for sel in baris.cells:
                    isi += sel.text + "\n"

        for relasi in dokumen.part.rels.values():
            if "image" in relasi.reltype:
                keterangan = baca_gambar(relasi.target_part.blob)
                if keterangan:
                    isi += f"\n[Isi Gambar]: {keterangan}\n"

        karakter_per_halaman = 3000

        for awal in range(0, len(isi), karakter_per_halaman):
            teks_halaman = isi[awal:awal + karakter_per_halaman].strip()

            if teks_halaman:
                nomor = (awal // karakter_per_halaman) + 1
                daftar_bagian.append({
                    "label": f"Halaman {nomor} (simulasi)",
                    "teks": teks_halaman,
                })

    # PPTX: gunakan nomor slide asli
    elif nama.endswith(".pptx"):
        presentasi = Presentation(io.BytesIO(data))

        for nomor, slide in enumerate(presentasi.slides, start=1):
            isi = ""

            for bentuk in slide.shapes:
                if bentuk.has_text_frame:
                    isi += bentuk.text_frame.text + "\n"

                if hasattr(bentuk, "image"):
                    keterangan = baca_gambar(bentuk.image.blob)
                    if keterangan:
                        isi += f"\n[Isi Gambar]: {keterangan}\n"

            if isi.strip():
                daftar_bagian.append({
                    "label": f"Slide {nomor}",
                    "teks": isi.strip(),
                })

    # Gambar: baca isi gambar dengan Gemini Vision
    elif nama.endswith((".png", ".jpg", ".jpeg")):
        keterangan = baca_gambar(data)

        if keterangan.strip():
            daftar_bagian.append({
                "label": "Gambar",
                "teks": keterangan.strip(),
            })

    # TXT dan format teks lainnya: nomor bagian disimulasikan
    else:
        isi = data.decode("utf-8", errors="ignore").strip()
        karakter_per_bagian = 3000

        for awal in range(0, len(isi), karakter_per_bagian):
            teks_bagian = isi[awal:awal + karakter_per_bagian].strip()

            if teks_bagian:
                nomor = (awal // karakter_per_bagian) + 1
                daftar_bagian.append({
                    "label": f"Bagian {nomor}",
                    "teks": teks_bagian,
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