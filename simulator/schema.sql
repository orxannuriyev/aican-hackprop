create schema if not exists sim;
create table if not exists sim.sessions(sid text primary key, team text not null, state text not null, fault text, current_rid text, created double precision not null);
create table if not exists sim.turns(rid text primary key, sid text not null references sim.sessions(sid), token_hash text not null unique, ver integer not null, created double precision not null);
create table if not exists sim.orders(sid text not null references sim.sessions(sid), quote_rid text not null, rid text not null, body text not null, receipt text not null, primary key(sid, quote_rid), unique(sid, rid));
create table if not exists sim.voided(sid text not null, quote_rid text not null, primary key(sid, quote_rid));
create table if not exists sim.events(seq bigint generated always as identity primary key, sid text not null references sim.sessions(sid), rid text, kind text not null, detail text not null, created double precision not null);
create index if not exists history on sim.events(sid, seq);
alter table sim.sessions enable row level security; alter table sim.turns enable row level security;
alter table sim.orders enable row level security; alter table sim.voided enable row level security; alter table sim.events enable row level security;
