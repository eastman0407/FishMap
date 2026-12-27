-- Supabase SQL Editor에서 한 번 실행한다. 회원 한 명에 저장 묶음 한 줄.
-- 가입 동의 기록. 동의 시각은 서버가 찍는다.
create table if not exists public.consents (
  user_id uuid primary key default auth.uid() references auth.users(id) on delete cascade,
  version integer not null,
  agreed_at timestamptz not null default now()
);
alter table public.consents enable row level security;
revoke all on public.consents from anon, authenticated;
grant select on public.consents to authenticated;
-- 앱의 저장(upsert)은 보낸 열을 모두 고치려 하므로 user_id도 update를 준다. 남의 줄은 아래 RLS가 막는다
grant insert (user_id, version), update (user_id, version) on public.consents to authenticated;
create policy "own consent read"   on public.consents for select to authenticated using (user_id = auth.uid());
create policy "own consent insert" on public.consents for insert to authenticated with check (user_id = auth.uid());
create policy "own consent update" on public.consents for update to authenticated using (user_id = auth.uid()) with check (user_id = auth.uid());

-- 다시 동의하면 동의 시각도 새로 찍는다
create or replace function public.touch_consent() returns trigger language plpgsql set search_path = ''
as $$ begin new.agreed_at = now(); return new; end $$;
create trigger consents_touch before update on public.consents for each row execute function public.touch_consent();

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
create policy "own row insert" on public.backups for insert to authenticated
  with check (user_id = auth.uid() and exists (select 1 from public.consents c where c.user_id = auth.uid() and c.version >= 1));   -- 동의 없이는 저장 안 됨. 약관을 바꾸면 이 숫자도 올린다
create policy "own row update" on public.backups for update to authenticated using (user_id = auth.uid())
  with check (user_id = auth.uid() and exists (select 1 from public.consents c where c.user_id = auth.uid() and c.version >= 1));

-- 회원 탈퇴: 자기 계정만 지운다. 저장 묶음은 cascade로 함께 지워진다.
create or replace function public.delete_me() returns void
language sql security definer set search_path = ''
as $$ delete from auth.users where id = auth.uid(); $$;
revoke all on function public.delete_me() from public, anon;
grant execute on function public.delete_me() to authenticated;

-- 동의하지 않고 창만 닫은 계정은 7일 뒤 지운다(개인정보처리방침 2번). 날마다 한 번.
-- 실패하면 Dashboard → Integrations → Cron에서 pg_cron을 먼저 켠다
create extension if not exists pg_cron;
select cron.schedule('drop-unconsented', '17 3 * * *', $$
  delete from auth.users u where u.created_at < now() - interval '7 days'
    and not exists (select 1 from public.consents c where c.user_id = u.id)
$$);
