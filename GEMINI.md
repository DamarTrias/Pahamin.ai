# Aturan Proyek Pahamin (RAG dengan RLS)

Ikuti aturan berikut setiap kali membantu pengembangan proyek ini:

1. **Gunakan Fitur Resmi Dokumentasi (UI & Backend `core/`):**
   - Untuk **`ui/`**: selalu utamakan komponen bawaan resmi dari dokumentasi Streamlit (`st.dataframe` dengan `on_select="rerun"`, `st.data_editor`, `st.form`, `st.tabs`, `st.chat_message`, `st.chat_input`, `st.metric(..., border=True)`, `st.segmented_control`, `filter_mode=None` pada `st.selectbox`).
   - Untuk **`core/`**: selalu utamakan API resmi dari dokumentasi masing-masing library (Supabase Python SDK, LangChain, PyMuPDF, serta `@st.cache_resource` / `@st.cache_data` dari dokumentasi Streamlit), tanpa trik atau logika custom yang rumit.
   - **Aturan Caching Streamlit (Aman RLS):** gunakan `@st.cache_resource` hanya untuk model AI tanpa status login (`ChatGroq`, `GoogleGenerativeAIEmbeddings`); simpan klien auth `supabase` per sesi di `st.session_state`; sertakan `user_id` (dan awalan `_supabase`) di `@st.cache_data` agar cache antar user tetap terpisah.
   - Jangan membuat logika manual (seperti loop checkbox manual atau manipulasi state kompleks) jika dokumentasi resmi sudah menyediakan fitur bawaannya.

2. **Kode Sederhana & Mudah Dipahami Pemula:**
   - Tulis kode yang ringkas, bersih, dan mudah dijelaskan untuk presentasi/sidang (baik di `ui/` maupun `core/`).
   - Gunakan kontrol alur Python standar (`if/else`, perulangan `for` biasa) dan hindari sintaks singkat yang membingungkan pemula.
   - Hindari kelas/abstraksi berlebihan; samakan struktur data return `core/` dengan nama key yang sudah dipakai di `ui/`.
   - Berikan penjelasan sederhana dalam bahasa Indonesia tanpa istilah teknis yang terlalu berat.
   - Jika memberikan contoh data dummy, cukup gunakan 1–2 data saja.

3. **Tampilkan Kode di Chat Terlebih Dahulu:**
   - Jangan langsung membuat atau mengedit file di codebase kecuali pengguna secara eksplisit meminta untuk menerapkannya ke file. Tampilkan kode di chat terlebih dahulu agar pengguna dapat membaca dan menyetujuinya.
