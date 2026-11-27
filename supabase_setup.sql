-- ACE Badminton Academy starter database
-- Run in Supabase SQL Editor. Creates tables, role helpers and RLS policies.

create extension if not exists pgcrypto;

create table if not exists public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  full_name text not null,
  role text not null check (role in ('Admin','Coach','Parent','Student')),
  created_at timestamptz not null default now()
);

create table if not exists public.coaches (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  mobile text,
  speciality text,
  auth_user_id uuid references auth.users(id) on delete set null,
  created_at timestamptz not null default now()
);

create table if not exists public.batches (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  timing text,
  days text[] default '{}',
  coach_id uuid references public.coaches(id) on delete set null,
  created_at timestamptz not null default now()
);

create table if not exists public.students (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  age integer,
  parent_name text,
  parent_mobile text,
  parent_user_id uuid references auth.users(id) on delete set null,
  student_user_id uuid references auth.users(id) on delete set null,
  batch_id uuid references public.batches(id) on delete set null,
  court text check (court in ('C1','C2','C3','C4','C5','C6')),
  monthly_fee numeric(10,2) default 0,
  created_at timestamptz not null default now()
);

create table if not exists public.attendance (
  id uuid primary key default gen_random_uuid(),
  student_id uuid not null references public.students(id) on delete cascade,
  attendance_date date not null,
  status text not null check (status in ('Present','Absent')),
  marked_by uuid references auth.users(id),
  created_at timestamptz not null default now(),
  unique(student_id, attendance_date)
);

create table if not exists public.fee_payments (
  id uuid primary key default gen_random_uuid(),
  student_id uuid not null references public.students(id) on delete cascade,
  fee_month text not null,
  amount numeric(10,2) not null check (amount > 0),
  status text not null check (status in ('Paid','Pending')),
  payment_date date default current_date,
  created_at timestamptz not null default now()
);

create or replace function public.current_role()
returns text language sql stable security definer set search_path = public
as $$ select role from public.profiles where id = auth.uid() $$;

create or replace function public.is_admin()
returns boolean language sql stable security definer set search_path = public
as $$ select coalesce(public.current_role() = 'Admin', false) $$;

create or replace function public.can_access_student(target_student uuid)
returns boolean language sql stable security definer set search_path = public
as $$
 select
   public.is_admin()
   or public.current_role() = 'Coach'
   or exists (
     select 1 from public.students s
     where s.id = target_student
       and (s.parent_user_id = auth.uid() or s.student_user_id = auth.uid())
   )
$$;

alter table public.profiles enable row level security;
alter table public.coaches enable row level security;
alter table public.batches enable row level security;
alter table public.students enable row level security;
alter table public.attendance enable row level security;
alter table public.fee_payments enable row level security;

-- Profiles: users can read their own profile; Admin can read/manage all.
drop policy if exists "profile self or admin read" on public.profiles;
create policy "profile self or admin read" on public.profiles for select
using (id = auth.uid() or public.is_admin());
drop policy if exists "admin manages profiles" on public.profiles;
create policy "admin manages profiles" on public.profiles for all
using (public.is_admin()) with check (public.is_admin());

-- Admin manages academy setup; authenticated users can read basic batches/coaches.
drop policy if exists "authenticated read coaches" on public.coaches;
create policy "authenticated read coaches" on public.coaches for select to authenticated using (true);
drop policy if exists "admin manages coaches" on public.coaches;
create policy "admin manages coaches" on public.coaches for all to authenticated
using (public.is_admin()) with check (public.is_admin());

drop policy if exists "authenticated read batches" on public.batches;
create policy "authenticated read batches" on public.batches for select to authenticated using (true);
drop policy if exists "admin manages batches" on public.batches;
create policy "admin manages batches" on public.batches for all to authenticated
using (public.is_admin()) with check (public.is_admin());

-- Students: Admin/Coach can read; parent/student only their linked row.
drop policy if exists "read permitted students" on public.students;
create policy "read permitted students" on public.students for select to authenticated
using (public.is_admin() or public.current_role() = 'Coach'
or parent_user_id = auth.uid() or student_user_id = auth.uid());
drop policy if exists "admin manages students" on public.students;
create policy "admin manages students" on public.students for all to authenticated
using (public.is_admin()) with check (public.is_admin());

-- Attendance: Admin/Coach manage; linked parent/student can read their own.
drop policy if exists "read permitted attendance" on public.attendance;
create policy "read permitted attendance" on public.attendance for select to authenticated
using (public.can_access_student(student_id));
drop policy if exists "admin coach insert attendance" on public.attendance;
create policy "admin coach insert attendance" on public.attendance for insert to authenticated
with check (public.is_admin() or public.current_role() = 'Coach');
drop policy if exists "admin coach update attendance" on public.attendance;
create policy "admin coach update attendance" on public.attendance for update to authenticated
using (public.is_admin() or public.current_role() = 'Coach')
with check (public.is_admin() or public.current_role() = 'Coach');
drop policy if exists "admin deletes attendance" on public.attendance;
create policy "admin deletes attendance" on public.attendance for delete to authenticated
using (public.is_admin());

-- Fees: Admin manages; linked parent/student can read their own.
drop policy if exists "read permitted fees" on public.fee_payments;
create policy "read permitted fees" on public.fee_payments for select to authenticated
using (public.can_access_student(student_id));
drop policy if exists "admin manages fees" on public.fee_payments;
create policy "admin manages fees" on public.fee_payments for all to authenticated
using (public.is_admin()) with check (public.is_admin());

-- Helpful indexes
create index if not exists students_parent_user_idx on public.students(parent_user_id);
create index if not exists students_student_user_idx on public.students(student_user_id);
create index if not exists attendance_date_idx on public.attendance(attendance_date);
create index if not exists fee_payments_student_idx on public.fee_payments(student_id);
