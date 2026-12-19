-- Run once after schema.sql. Replace the password; it belongs in DATABASE_URL only.
create role hp_app login nosuperuser nocreatedb nocreaterole password 'CHANGE_ME';
alter role hp_app set statement_timeout = '8s';
grant usage on schema hp to hp_app;
grant select, insert, update on all tables in schema hp to hp_app;
revoke execute on all functions in schema hp from public;
grant execute on all functions in schema hp to hp_app;
create policy app on hp.sessions to hp_app using (true) with check (true);
create policy app on hp.requests to hp_app using (true) with check (true);
create policy app on hp.activations to hp_app using (true) with check (true);
create policy app on hp.feedback to hp_app using (true) with check (true);
-- Search index (db/kb_index.sql): the running service may only read it. To refill it with `python -m hp.index`, use the owner role,
-- or grant insert, update, delete on both tables to hp_app for the duration.
revoke insert, update, delete on hp.kb_sections, hp.kb_terms from hp_app;
create policy kb_read on hp.kb_sections for select to hp_app using (true);
create policy kb_read on hp.kb_terms for select to hp_app using (true);
-- Keeps the function and both prompt caches warm.
create extension if not exists pg_net;
create extension if not exists pg_cron;
select cron.schedule('aican-keep-warm', '*/4 * * * *',
  $$select net.http_get('https://YOUR-DOMAIN/health?warm=1', timeout_milliseconds := 20000)$$);
