-- Jalankan di Supabase: SQL Editor -> New query -> Run

-- 0. Pastikan ekstensi vektor aktif
create extension if not exists vector;

-- 1. Aktifkan RLS di semua tabel
alter table profiles      enable row level security;
alter table documents     enable row level security;
alter table chunks        enable row level security;
alter table chat_sessions enable row level security;
alter table chat_messages enable row level security;

-- 2. Policy: setiap pengguna hanya boleh mengakses barisnya sendiri
create policy profiles_select_own on profiles
  for select using (id = (select auth.uid()));

create policy documents_own on documents
  for all using (user_id = (select auth.uid()))
  with check (user_id = (select auth.uid()));

create policy chunks_own on chunks
  for all using (user_id = (select auth.uid()))
  with check (user_id = (select auth.uid()));

create policy chat_sessions_own on chat_sessions
  for all using (user_id = (select auth.uid()))
  with check (user_id = (select auth.uid()));

create policy chat_messages_own on chat_messages
  for all using (user_id = (select auth.uid()))
  with check (user_id = (select auth.uid()));

-- 3. Fungsi pencarian vektor (dipanggil lewat supabase.rpc("match_chunks", ...))
--    Tanpa "security definer", sehingga RLS tetap berlaku
create or replace function match_chunks(
  query_embedding vector(768),
  match_count int,
  filter_document_id uuid default null
)
returns table (content text, citation text, similarity float)
language sql stable
as $$
  select c.content, c.citation, 1 - (c.embedding <=> query_embedding) as similarity
  from chunks c
  where c.user_id = (select auth.uid())
    and (filter_document_id is null or c.document_id = filter_document_id)
  order by c.embedding <=> query_embedding
  limit match_count;
$$;

-- 4. (Opsional) indeks supaya pencarian cepat
create index if not exists chunks_embedding_idx
  on chunks using hnsw (embedding vector_cosine_ops);

-- CATATAN: kolom chunks.embedding harus bertipe vector(768).
-- Jika sebelumnya vector(3072), hapus data lama lalu ubah tipenya:
--   delete from chunks;
--   alter table chunks alter column embedding type vector(768);
