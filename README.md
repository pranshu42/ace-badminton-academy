# ACE Badminton Academy — Streamlit + Supabase

This is the Supabase-based Streamlit app package for ACE Badminton Academy. It is intended for initial deployment and testing with dummy accounts/data before any real customer or payment use.

## Files
- `app.py` — Streamlit application
- `requirements.txt` — Python dependencies
- `supabase_setup.sql` — database schema, triggers, views and RLS policies
- `assets/ace_logo.png` — Academy logo
- `.streamlit/config.toml` — Streamlit theme

## Existing Supabase project
Use the already-created `ACE-Badminton-Academy` project. Do not create another project and do not use the Neon connection string.

## Setup checklist
1. In Supabase, open the ACE project and go to SQL Editor.
2. Run `supabase_setup.sql` once. If you already ran it successfully and the tables are visible, do not run it again unless you understand the migration effects.
3. In Supabase Authentication settings, disable email confirmation for this initial alias-based login approach. The app maps Pay & Play mobile numbers to an internal email alias and Member IDs to an internal email alias. This does not verify phone ownership.
4. Create the Admin user in Supabase Authentication → Users using a real email and password.
5. Ensure the Admin has a matching row in `public.profiles` (the SQL trigger creates it for users created after the schema is installed). Promote it using SQL:

```sql
update public.profiles
set role = 'admin'
where id = 'PASTE-ADMIN-USER-UUID';
```

6. Upload the contents of this folder to the root of the GitHub repository. Keep `assets/ace_logo.png` inside the `assets` folder and `.streamlit/config.toml` inside `.streamlit`.
7. On Streamlit Community Cloud, create an app from the GitHub repository. Main file: `app.py`.
8. In Streamlit app → Settings → Secrets, add:

```toml
SUPABASE_URL = "https://YOUR-PROJECT-REF.supabase.co"
SUPABASE_ANON_KEY = "YOUR-ANON-OR-PUBLISHABLE-KEY"
```

Use only the Supabase anon/publishable key. Never place the `service_role` key in GitHub, Streamlit code, or client-visible settings.

## Login
- Admin: use the actual email and password created in Supabase Auth.
- Monthly/Court Membership: use Member ID and password. The app internally maps the ID to an email alias.
- Pay & Play: use mobile number and password. The app internally maps the number to an email alias.
- Passwords must be at least 8 characters for self-registration.

## Implemented in this build
- Navy/gold ACE branding and logo.
- Admin and member login; member self-registration.
- Six courts (C1–C6) and hourly schedule: Mon–Sat 5–11 AM and 7–11 PM for customers; 11 AM–7 PM Admin-only; Sunday 5 AM–11 PM.
- Court booking, availability checks, multi-court selection and Court Membership hour deduction by database trigger.
- Pay & Play rate setting and cash-pending payment records; ACE Coins credited when Admin marks eligible Pay & Play payment as paid.
- 250 ACE Coins redemption for one free hour.
- Admin court blocks, monthly court reservation date ranges and one-day release.
- Member search and balance/status adjustments.
- Booking status controls, daily collection report, refunds list, waitlist list and activity log.
- Member booking history and self-cancellation at least four hours before slot; eligible Court Membership hour is returned.

## Not yet implemented / important limitations
- No Cashfree or other automatic payment gateway verification.
- No WhatsApp/SMS/push notifications.
- No PDF receipt generation.
- No QR check-in or digital member card (these were excluded by request).
- No full membership freeze workflow, automatic renewal reminder scheduler, automated no-show resale/refund workflow, or one-click backup/restore.
- Monthly members' reserved court is managed by Admin. This build does not implement a full daily one-hour attendance/usage ledger for monthly members.
- Admin dashboard auto-completes expired bookings only when the Admin opens the dashboard; it is not a background scheduler.
- Mobile-number/password login is not proof of phone ownership. Anyone who knows both values may access that account. Use strong passwords and reset compromised accounts.
- This is not a security-audited commercial system. Test with dummy data before real customers or money. Verify all permissions and booking/payment flows.
- Supabase and Streamlit free-tier limits and policies can change.
