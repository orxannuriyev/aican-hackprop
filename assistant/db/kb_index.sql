-- Hybrid search index for the knowledge base: BM25 over stemmed words + vector similarity, joined with Reciprocal Rank Fusion.
-- Filled by `python -m hp.index`, which re-embeds only the sections whose text changed.
create extension if not exists vector;

create table if not exists hp.kb_sections(
  source_id  text primary key,
  scope text not null, topic text not null, title text not null, body text not null,
  hash       text not null,                 -- of the embedded text and the model: unchanged hash, no new embedding
  len        int  not null,                 -- number of indexed words, for BM25 length normalisation
  embedding  vector(1024) not null,         -- text-embedding-3-large, shortened to 1024 dimensions
  updated_at timestamptz not null default now());

create table if not exists hp.kb_terms(
  term text not null, source_id text not null references hp.kb_sections on delete cascade, tf int not null,
  primary key (term, source_id));
create index if not exists kb_terms_section on hp.kb_terms(source_id);
create index if not exists kb_sections_embedding on hp.kb_sections using hnsw (embedding vector_cosine_ops);

alter table hp.kb_sections enable row level security;
alter table hp.kb_terms enable row level security;

-- Returns the best section ids. p_emb may be null: the search then uses words only.
create or replace function hp.search_kb(p_terms text[], p_emb text, p_k int) returns text[]
language sql stable as $$
  with stats as (select count(*)::float8 n, avg(len)::float8 a from hp.kb_sections),
  df as (select term, count(*)::float8 df from hp.kb_terms where term = any(p_terms) group by term),
  lex as (
    select source_id, row_number() over (order by score desc, source_id) r from (
      select t.source_id, sum(ln((n + 1) / (df + .5)) * tf * 2.2 / (tf + 1.2 * (.25 + .75 * len / a))) score
      from hp.kb_terms t join df using (term) join hp.kb_sections s using (source_id), stats
      group by t.source_id order by score desc, t.source_id limit 60) x),
  sem as (
    select source_id, row_number() over (order by d, source_id) r from (
      select source_id, embedding <=> p_emb::vector d from hp.kb_sections
      where p_emb is not null order by d limit 60) x)
  select coalesce(array_agg(source_id order by score desc, source_id), '{}') from (
    select source_id, coalesce(1.0 / (60 + lex.r), 0) + coalesce(1.0 / (60 + sem.r), 0) score
    from lex full join sem using (source_id) order by score desc, source_id limit p_k) f
$$;
do $$ declare s text; begin
  select n.nspname into s from pg_extension e join pg_namespace n on n.oid = e.extnamespace where e.extname = 'vector';
  execute format('alter function hp.search_kb(text[], text, int) set search_path = hp, %I, pg_temp', s);
end $$;
