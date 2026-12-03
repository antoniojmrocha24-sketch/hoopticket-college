# Hoopticket College: Supabase setup

About 20 minutes, once. After this the site runs on its own: real sign-in, live data, photo uploads, and coach invitations by email.

## How it works

- **Sign-in:** email + password. There is no public sign-up. People only get in by invitation.
- **Roles** (table `profiles`): `admin` (full dashboard + Team tab), `intern` (intern view), `coach` (Coach Portal only).
  The role comes from the signed-in login. The old `?as=admin` URL parameter is gone.
- **Coach invitations:** in the dashboard, add or edit a coach, fill in the **email**, tick **"Coach Portal access · the coach agreed"**, and save.
  The coach immediately gets an email → **set-password.html** (create password) → **Coach Portal**.
  The consent is stored on the coach (`portalAutorizado`, `portalAutorizadoEm`, `portalAutorizadoPor`) and so is the invitation (`convite`).
  "Send again" resends it. Unticking the box and saving removes the coach's access.
- **Forgot your password?** on the sign-in page → email → the same set-password page.
- **Security:** the database enforces the rules (`supabase/schema.sql`), not the pages.
  Coaches can't read the tables at all. They only get public player fields (no documents, contacts or full-game video), their own shortlist and their requests.
  Interns can't see admin reviews or other people's work logs.

## Files

| File | What it is |
|---|---|
| `site/config.js` | **Edit this:** your Supabase URL + anon key |
| `site/claude-shim.js` | Supabase backend behind the pages' original `window.claude.use(...)` API, plus the sign-in gate |
| `site/index.html` | Sign in |
| `site/forgot-password.html` | Request a reset link |
| `site/set-password.html` | The page the invitation / reset email opens: create or choose a password |
| `supabase/schema.sql` | Tables, access rules, coach portal functions, realtime, photo storage |
| `supabase/seed-admins.sql` | Makes the first admins |
| `supabase/functions/invite/` | Edge Function that sends invitations (coaches and staff) |
| `supabase/templates/*.html` | Branded "Invite user" and "Reset password" emails |

## Steps

1. **Create the project** at supabase.com → New project (choose an EU region if most users are in Europe).

2. **Database:** SQL Editor → paste all of `supabase/schema.sql` → Run.

3. **Host the `site/` folder** on any static host (Netlify, Vercel, Cloudflare Pages, GitHub Pages…), e.g. `https://app.hoopticket.com`.
   Put your project URL and **anon public** key (Project Settings → API) into `site/config.js` first.

4. **Auth settings** (Authentication):
   - *Sign In / Providers → Email:* enabled. **Turn off "Allow new users to sign up"** (invitation only).
   - *URL Configuration:* **Site URL** = your site address (e.g. `https://app.hoopticket.com`).
     **Redirect URLs:** add `https://app.hoopticket.com/set-password.html`.
   - *Emails → SMTP Settings:* **set up your own SMTP** (Resend, Postmark, Brevo, Google Workspace…), with a sender like `noreply@hoopticket.com`.
     Supabase's built-in mailer is for testing only: it sends very few emails per hour and may only deliver to your own team's addresses.
   - *Emails → Templates:* paste `supabase/templates/invite.html` into **Invite user** (subject: `Your Hoopticket College Coach Portal access`)
     and `recovery.html` into **Reset password** (subject: `Choose a new Hoopticket College password`).
   - *Email link expiry* (Email provider settings → "Email OTP Expiration"): `86400` (24 h), so coaches have a day to open the invitation.

5. **Edge Function** (needs the Supabase CLI: `npm i -g supabase`):

```bash
supabase login
```

```bash
supabase link --project-ref YOUR-PROJECT-REF
```

```bash
supabase secrets set SITE_URL=https://app.hoopticket.com
```

```bash
supabase functions deploy invite
```

6. **First admins:** Authentication → Users → *Add user* → *Send invitation* for António and Omar.
   Then edit the emails in `supabase/seed-admins.sql` and run it in the SQL editor. They open the email, create a password, and are in.

7. **Interns:** sign in as admin → Team → Access → **+ Invite** (Intern or Admin).

## Moving the existing data over

The data in the old Claude artifact isn't copied automatically. If you export it as JSON (`{ "jogadores": [{id, …}], "treinadores": [...] }`), each document becomes one row:

```sql
insert into public.docs (path, collection, id, data)
values ('jogadores/<id>', 'jogadores', '<id>', '{ ...the player fields... }'::jsonb);
```

Old photo URLs (`/_blob/...`) only worked inside claude.ai. Re-upload those photos from the player profile.

## Checking it works

- Sign in as admin → Coaches → + New coach with your own second email, tick the box, Save → the email arrives → create password → Coach Portal.
- On the sign-in page, "Forgot your password?" → email → choose a new password.
- Supabase → Edge Functions → invite → Logs shows any sending errors (usually SMTP or redirect URL settings).
