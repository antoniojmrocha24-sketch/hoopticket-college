// Hoopticket College · "invite" Edge Function
// Sends the sign-in invitation email. Called by the dashboard:
//   { kind: "coach", treinadorId }          → staff (admin or intern), coach must have an email AND portal consent
//   { kind: "staff", email, nome, papel }   → admins only, papel = "intern" | "admin"
//   { kind: "coach-revoke", treinadorId }   → staff: removes the coach's portal access (consent withdrawn)
// New people get Supabase's "Invite user" email; people who already have a login get the
// "Reset password" email (same link to set-password.html), so a resend always works.
//
// Deploy:  supabase functions deploy invite
// Secrets: supabase secrets set SITE_URL=https://your-site.example   (folder that holds index.html)
import { createClient } from "npm:@supabase/supabase-js@2.45.4";

const URL_ = Deno.env.get("SUPABASE_URL")!;
const ANON = Deno.env.get("SUPABASE_ANON_KEY")!;
const SERVICE = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
// The site address is not secret: a SITE_URL secret, if set, overrides it.
const SITE = (Deno.env.get("SITE_URL") || "https://startling-belekoy-a5c847.netlify.app").replace(/\/+$/, "");

const CORS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};
const out = (status: number, body: unknown) =>
  new Response(JSON.stringify(body), { status, headers: { ...CORS, "Content-Type": "application/json" } });
const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

Deno.serve(async (req) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: CORS });
  if (req.method !== "POST") return out(405, { error: "Method not allowed" });
  if (!SITE) return out(500, { error: "SITE_URL secret is not set on the function." });

  // Who is calling?
  const jwt = (req.headers.get("Authorization") || "").replace(/^Bearer\s+/i, "");
  const admin = createClient(URL_, SERVICE, { auth: { persistSession: false } });
  const { data: who } = await admin.auth.getUser(jwt);
  if (!who?.user) return out(401, { error: "Please sign in again." });
  const { data: caller } = await admin.from("profiles").select("id, papel").eq("id", who.user.id).maybeSingle();
  if (!caller || !["admin", "intern"].includes(caller.papel)) return out(403, { error: "Only the Hoopticket team can send invitations." });

  let body: Record<string, unknown> = {};
  try { body = await req.json(); } catch { return out(400, { error: "Bad request" }); }
  const redirectTo = SITE + "/set-password.html";

  if (body.kind === "coach-revoke") {
    const tid = String(body.treinadorId || "");
    await admin.from("profiles").delete().eq("papel", "coach").eq("treinador_id", tid);
    await admin.rpc("doc_update", { p_path: "treinadores/" + tid,
      p_patch: { portalAutorizado: false, convite: { estado: "revoked", em: new Date().toISOString(), por: caller.id } } });
    return out(200, { ok: true });
  }

  let email = "", nome = "", papel = "", treinadorId: string | null = null, docData: Record<string, unknown> | null = null;

  if (body.kind === "coach") {
    treinadorId = String(body.treinadorId || "");
    const { data: doc } = await admin.from("docs").select("data").eq("path", "treinadores/" + treinadorId).maybeSingle();
    if (!doc) return out(404, { error: "Coach not found." });
    docData = doc.data as Record<string, unknown>;
    email = String(docData.email || "").trim().toLowerCase();
    nome = String(docData.nome || "");
    papel = "coach";
    if (docData.portalAutorizado !== true) return out(400, { error: "Tick the coach's consent to portal access first." });
  } else if (body.kind === "staff") {
    if (caller.papel !== "admin") return out(403, { error: "Only admins can invite team members." });
    email = String(body.email || "").trim().toLowerCase();
    nome = String(body.nome || "").trim();
    papel = String(body.papel || "");
    if (!["intern", "admin"].includes(papel)) return out(400, { error: "Choose Intern or Admin." });
  } else return out(400, { error: "Bad request" });

  if (!EMAIL.test(email)) return out(400, { error: "Add a valid email first." });

  // Never turn a staff login into a coach login (or the other way round) by accident.
  const { data: existing } = await admin.from("profiles").select("id, papel, nome, treinador_id").ilike("email", email).maybeSingle();
  if (existing && existing.papel !== papel && (existing.papel === "coach" || papel === "coach"))
    return out(409, { error: existing.papel === "coach" ? "This email already belongs to a coach login." : "This email belongs to a Hoopticket team member." });

  // Send the email.
  let uid: string | null = (await admin.rpc("user_id_by_email", { p_email: email })).data ?? null;
  let modo = "invite";
  if (!uid) {
    const { data, error } = await admin.auth.admin.inviteUserByEmail(email, { redirectTo, data: { nome, papel } });   // papel picks the coach or team version of the email
    if (error) return out(502, { error: "Email could not be sent: " + error.message });
    uid = data.user.id;
  } else {
    modo = "reset";
    const pub = createClient(URL_, ANON, { auth: { persistSession: false } });
    const { error } = await pub.auth.resetPasswordForEmail(email, { redirectTo });
    if (error) return out(502, { error: "Email could not be sent: " + error.message });
  }

  // Give the login its role.
  const { error: pe } = await admin.from("profiles").upsert({ id: uid, email, nome: nome || existing?.nome || "", papel, treinador_id: treinadorId });
  if (pe) return out(500, { error: "Invitation sent, but the access could not be saved: " + pe.message });

  // Record it on the coach (shown in the dashboard).
  const em = new Date().toISOString();
  if (treinadorId) {
    await admin.rpc("doc_update", { p_path: "treinadores/" + treinadorId,
      p_patch: { convite: { estado: "sent", email, em, por: caller.id, modo } } });
  }
  return out(200, { ok: true, email, modo, em });
});
