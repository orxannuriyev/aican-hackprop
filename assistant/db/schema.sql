-- HackProp assistant: conversation memory, request idempotency, activation audit.
-- Lives in its own schema, which Supabase does not expose through its public REST API.
-- account_token is never stored anywhere.
create schema if not exists hp;

create table if not exists hp.sessions(
  session_id text primary key,
  history    jsonb not null default '[]',   -- last 12 turns: [{"u": message, "a": reply}]
  state      jsonb not null default '{}',   -- prefs (budget, wallet), pending offer, last void reason
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now());

create table if not exists hp.requests(
  session_id  text not null,
  request_id  text not null,
  owner       text not null,                -- which function invocation holds the claim
  status      text not null default 'processing' check (status in ('processing','done')),
  response    jsonb,
  meta        jsonb,                        -- latency per stage, provider; no token, no message
  claimed_at  timestamptz not null default now(),
  finished_at timestamptz,
  primary key (session_id, request_id));

create table if not exists hp.activations(
  id bigint generated always as identity primary key,
  session_id text not null, quote_request_id text not null, request_id text not null,
  pack_id text not null, version int not null, mobile_q int not null, wallet_q int not null,
  status text not null default 'sent' check (status in ('sent','activated','rejected','unknown')),
  receipt_id text, detail text,
  created_at timestamptz not null default now(), updated_at timestamptz not null default now(),
  unique (session_id, quote_request_id));   -- one activation attempt per offer, ever

-- Thumbs and "was it solved?" from the web chat. session_label is a keyed hash, never the session id itself.
create table if not exists hp.feedback(
  id            bigint generated always as identity primary key,
  session_label text not null,
  request_id    text not null,               -- which answer was rated
  kind          text not null check (kind in ('rating','resolution')),
  value         text not null check (value in ('up','down','yes','no')),
  reason        text check (reason in ('wrong','tone','not_asked','other')),
  comment       text check (char_length(comment) <= 255),
  created_at    timestamptz not null default now(), updated_at timestamptz not null default now(),
  unique (session_label, request_id, kind)); -- a changed mind replaces the first vote

alter table hp.feedback enable row level security;
alter table hp.sessions enable row level security;
alter table hp.requests enable row level security;
alter table hp.activations enable row level security;

-- Round trip 1: claim the request atomically and load the conversation.
-- Messages of one conversation are answered one at a time: otherwise a "no" and a "yes" sent together would both start from
-- the same state, and the later writer would erase the other's decision. While an earlier message is being answered the caller
-- gets status 'busy' with same = false and asks again.
create or replace function hp.begin_turn(p_sid text, p_rid text, p_owner text) returns jsonb
language plpgsql as $$
declare r hp.requests; s hp.sessions; recovered boolean := false;
begin
  perform pg_advisory_xact_lock(hashtextextended(p_sid, 0));
  if exists (select 1 from hp.requests where session_id = p_sid and request_id <> p_rid
               and status = 'processing' and claimed_at > now() - interval '20 seconds')  -- longer than any turn may take
     and not exists (select 1 from hp.requests where session_id = p_sid and request_id = p_rid) then
    return jsonb_build_object('status', 'busy', 'same', false);
  end if;
  insert into hp.requests(session_id, request_id, owner) values (p_sid, p_rid, p_owner)
    on conflict do nothing;
  if not found then
    select * into r from hp.requests where session_id = p_sid and request_id = p_rid;
    if r.status = 'done' then
      return jsonb_build_object('status', 'done', 'response', r.response);
    end if;
    if r.owner <> p_owner then
      -- A claim older than the function time limit belongs to a dead invocation.
      update hp.requests set owner = p_owner, claimed_at = now()
        where session_id = p_sid and request_id = p_rid and status = 'processing'
          and claimed_at < now() - interval '30 seconds';
      if not found then return jsonb_build_object('status', 'busy', 'same', true); end if;
      recovered := true;
    end if;
  end if;
  select * into s from hp.sessions where session_id = p_sid;
  return jsonb_build_object('status', 'mine', 'recovered', recovered,
    'history', coalesce(s.history, '[]'::jsonb), 'state', coalesce(s.state, '{}'::jsonb));
end $$;

-- Round trip 2: store the answer and the new conversation state together.
create or replace function hp.finish_turn(p_sid text, p_rid text, p_owner text,
  p_response jsonb, p_meta jsonb, p_entry jsonb, p_state jsonb) returns boolean
language plpgsql as $$
begin
  update hp.requests set status = 'done', response = p_response, meta = p_meta, finished_at = now()
    where session_id = p_sid and request_id = p_rid and owner = p_owner and status = 'processing';
  if not found then return false; end if;
  insert into hp.sessions as s (session_id, history, state)
    values (p_sid, jsonb_build_array(p_entry), p_state)
    on conflict (session_id) do update set
      history = (select coalesce(jsonb_agg(e order by n), '[]'::jsonb) from (
                   select e, n from jsonb_array_elements(s.history || jsonb_build_array(p_entry))
                     with ordinality t(e, n) order by n desc limit 12) last),
      state = excluded.state, updated_at = now();
  return true;
end $$;

-- Purchase only: true for the single caller allowed to send /activate for this offer, and only while the stored
-- conversation still holds exactly this offer (a refusal or a newer offer ends the old one).
create or replace function hp.claim_activation(p_sid text, p_quote text, p_rid text,
  p_pack text, p_version int, p_mobile int, p_wallet int) returns boolean
language plpgsql as $$
begin
  perform 1 from hp.sessions where session_id = p_sid and state->'offer'->>'quote_request_id' = p_quote
    and state->'offer'->>'pack_id' = p_pack for update;
  if not found then return false; end if;
  insert into hp.activations(session_id, quote_request_id, request_id, pack_id, version, mobile_q, wallet_q)
    values (p_sid, p_quote, p_rid, p_pack, p_version, p_mobile, p_wallet) on conflict do nothing;
  return found;
end $$;

-- Only an answer that was really given can be rated, so the public endpoint cannot be used to fill the table.
create or replace function hp.save_feedback(p_sid text, p_rid text, p_label text, p_kind text,
  p_value text, p_reason text, p_comment text) returns boolean
language plpgsql as $$
begin
  if not exists (select 1 from hp.requests where session_id = p_sid and request_id = p_rid and status = 'done') then return false; end if;
  insert into hp.feedback as f (session_label, request_id, kind, value, reason, comment)
    values (p_label, p_rid, p_kind, p_value, p_reason, p_comment)
    on conflict (session_label, request_id, kind) do update set
      value = excluded.value, reason = excluded.reason, comment = excluded.comment, updated_at = now();
  return true;
end $$;

-- Pin the search path so these functions cannot be redirected to look-alike objects.
do $$ declare f regprocedure; begin
  for f in select p.oid::regprocedure from pg_proc p join pg_namespace n on n.oid = p.pronamespace where n.nspname = 'hp'
    and p.proname in ('begin_turn', 'finish_turn', 'claim_activation')  -- search_kb (kb_index.sql) needs the vector schema and sets its own path
  loop execute format('alter function %s set search_path = hp, pg_temp', f); end loop;
end $$;
