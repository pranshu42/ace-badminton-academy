# ACE Badminton Academy – Streamlit Starter

## Features in this starter
- Supabase email/password login
- Role-based portal: Admin, Coach, Parent, Student
- Student, coach and batch records
- Attendance and fee records
- Six courts (C1–C6)
- Parent/student views limited to linked student records by Row Level Security (RLS)

## Setup
1. Create a Supabase project.
2. Open the Supabase SQL Editor and run `supabase_setup.sql`.
3. Create user accounts in Supabase Authentication > Users (email + password).
4. Add a matching row for each account in `profiles` with its role: Admin, Coach, Parent or Student.
5. For parent/student accounts, set `parent_user_id` or `student_user_id` on the matching `students` row.
6. Push `app.py`, `requirements.txt`, and `supabase_setup.sql` to a GitHub repository.
7. In Streamlit Community Cloud, deploy the repository with `app.py` as the main file.
8. In Streamlit app Settings > Secrets, add:

   SUPABASE_URL = "https://YOUR-PROJECT.supabase.co"
   SUPABASE_ANON_KEY = "YOUR_SUPABASE_ANON_KEY"

Use only the Supabase anon/publishable key in Streamlit secrets. Never put the service_role key in the app or GitHub.

## Important
This is a starter version. Before using with real student/parent data, test every role and RLS policy. The Coach interface currently uses academy-wide student/attendance access; refine it to assigned batches if required. The UI does not yet provide in-app user creation or password reset.
