-- Give the first admins their role. Run AFTER creating their logins:
--   Supabase → Authentication → Users → "Add user" → "Send invitation" (or "Create new user" with a password).
-- Change the emails/names below, then run in the SQL editor.
-- Everyone else (interns, other admins) can then be invited from the dashboard: Team → Access → + Invite.
insert into public.profiles (id, email, nome, papel)
select u.id, lower(u.email), v.nome, 'admin'
from auth.users u
join (values
  ('antonio@hoopticket.com', 'António Moreira Rocha'),
  ('omar@hoopticket.com',    'Omar')
) as v(email, nome) on lower(u.email) = v.email
on conflict (id) do update set papel = 'admin', nome = excluded.nome;

select email, nome, papel from public.profiles order by papel, email;
