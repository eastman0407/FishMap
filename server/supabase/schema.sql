-- Supabase SQL Editor에서 한 번 실행한다. 회원 한 명에 저장 묶음 한 줄.
create table if not exists public.backups (
  user_id uuid primary key default auth.uid() references auth.users(id) on delete cascade,
  data jsonb not null,
  rev integer not null default 1,
  updated_at timestamptz not null default now(),
  constraint backups_size check (pg_column_size(data) < 2000000)
);

alter table public.backups enable row level security;
revoke all on public.backups from anon;
grant select, insert, update on public.backups to authenticated;

create policy "own row read"   on public.backups for select to authenticated using (user_id = auth.uid());
create policy "own row insert" on public.backups for insert to authenticated with check (user_id = auth.uid());
create policy "own row update" on public.backups for update to authenticated using (user_id = auth.uid()) with check (user_id = auth.uid());

-- 회원 탈퇴: 자기 계정만 지운다. 저장 묶음은 cascade로 함께 지워진다.
create or replace function public.delete_me() returns void
language sql security definer set search_path = ''
as $$ delete from auth.users where id = auth.uid(); $$;
revoke all on function public.delete_me() from public, anon;
grant execute on function public.delete_me() to authenticated;
