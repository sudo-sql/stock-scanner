alter table public.user_watchlists enable row level security;
alter table public.system_settings enable row level security;
alter table public.real_time_signals enable row level security;
alter table public.executed_trades enable row level security;

create index if not exists idx_executed_trades_signal_id
    on public.executed_trades using btree (signal_id);

do $$
begin
    if not exists (
        select 1 from pg_policies
        where schemaname = 'public' and tablename = 'user_watchlists' and policyname = 'user_watchlists_select_own'
    ) then
        execute 'create policy user_watchlists_select_own
            on public.user_watchlists
            for select
            to authenticated
            using ((select auth.uid()) = user_id)';
    end if;

    if not exists (
        select 1 from pg_policies
        where schemaname = 'public' and tablename = 'user_watchlists' and policyname = 'user_watchlists_insert_own'
    ) then
        execute 'create policy user_watchlists_insert_own
            on public.user_watchlists
            for insert
            to authenticated
            with check ((select auth.uid()) = user_id)';
    end if;

    if not exists (
        select 1 from pg_policies
        where schemaname = 'public' and tablename = 'user_watchlists' and policyname = 'user_watchlists_update_own'
    ) then
        execute 'create policy user_watchlists_update_own
            on public.user_watchlists
            for update
            to authenticated
            using ((select auth.uid()) = user_id)
            with check ((select auth.uid()) = user_id)';
    end if;

    if not exists (
        select 1 from pg_policies
        where schemaname = 'public' and tablename = 'user_watchlists' and policyname = 'user_watchlists_delete_own'
    ) then
        execute 'create policy user_watchlists_delete_own
            on public.user_watchlists
            for delete
            to authenticated
            using ((select auth.uid()) = user_id)';
    end if;

    if not exists (
        select 1 from pg_policies
        where schemaname = 'public' and tablename = 'system_settings' and policyname = 'deny_direct_system_settings'
    ) then
        execute 'create policy deny_direct_system_settings
            on public.system_settings
            for all
            to anon, authenticated
            using (false)
            with check (false)';
    end if;

    if not exists (
        select 1 from pg_policies
        where schemaname = 'public' and tablename = 'real_time_signals' and policyname = 'deny_direct_real_time_signals'
    ) then
        execute 'create policy deny_direct_real_time_signals
            on public.real_time_signals
            for all
            to anon, authenticated
            using (false)
            with check (false)';
    end if;

    if not exists (
        select 1 from pg_policies
        where schemaname = 'public' and tablename = 'executed_trades' and policyname = 'deny_direct_executed_trades'
    ) then
        execute 'create policy deny_direct_executed_trades
            on public.executed_trades
            for all
            to anon, authenticated
            using (false)
            with check (false)';
    end if;
end $$;
