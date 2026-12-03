"""Hoopticket College prospect report: JSON in, clickable PDF out.
Usage: python3 build_pdf.py input.json output.pdf
input.json = {"coach":{...}, "needs":[{"label":..,"players":[player,...]}], "agent":{"name","role","email","phone"}, "date":"YYYY-MM-DD"}
"""
import sys, json, base64, html, datetime, asyncio, os, re
from playwright.async_api import async_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "node_modules/@fontsource")
E = lambda v: html.escape("" if v is None else str(v))
POS_EN = {"PG": "Point Guard", "SG": "Shooting Guard", "SF": "Small Forward", "PF": "Power Forward", "C": "Center"}

def b64(path): return base64.b64encode(open(path, "rb").read()).decode()
def num(v):
    try:
        if v is None or v == "": return None
        return float(v)
    except Exception: return None
def f1(v):
    n = num(v); return "—" if n is None else f"{n:.1f}"
def feet(cm):
    n = num(cm)
    if not n: return ""
    i = round(n / 2.54); return f"{i // 12}′{i % 12}″"
def age(dob):
    try:
        b = datetime.date.fromisoformat(dob); t = datetime.date.today()
        return t.year - b.year - ((t.month, t.day) < (b.month, b.day))
    except Exception: return None
def yt(u): return safe_url(u) if re.match(r"^https://(www\.|m\.)?(youtube\.com|youtu\.be)/", u or "") else ""
def safe_url(u): return u if isinstance(u, str) and re.match(r"^https://", u) else ""

# ---- eligibility: same rules as the dashboard ----
def doc_ok(j, k): return ((j.get("docs") or {}).get(k) or {}).get("s", "missing") in ("received", "verified", "na")
def elig(j):
    it = []
    ad = doc_ok(j, "transcripts") and doc_ok(j, "diploma"); gs = j.get("gradStatus") or ""
    it.append(("Academics", "g" if gs == "done" and ad else ("a" if (gs or ad or doc_ok(j, "transcripts")) else "r"),
               {"done": "Graduated" + ("" if ad else " · documents pending"), "final": "In final year of high school", "not": "Not yet graduating"}.get(gs, "Graduation status to confirm")))
    es, et = j.get("engScore"), j.get("engTest") or "none"
    it.append(("English", "g" if es else ("a" if et != "none" else "r"), f"{et} {es}" if es else (f"{et} planned" if et != "none" else "Test not taken yet")))
    pp = j.get("proPaid") or ""
    it.append(("Amateurism", {"no": "g", "yes": "r"}.get(pp, "a"), {"no": "Never paid beyond expenses", "yes": "Received club pay · review needed"}.get(pp, "To be confirmed")))
    cc = j.get("contratoClube") or ""
    it.append(("Club", "g" if cc in ("none", "released") else "a", {"none": "No club contract", "released": "Released from contract", "active": "Active contract" + (f" · buyout {j.get('buyout')}" if j.get("buyout") else "")}.get(cc, "Contract status to confirm")))
    reg = j.get("ncaaId") or doc_ok(j, "ncaaReg") or doc_ok(j, "naiaReg") or doc_ok(j, "incred")
    it.append(("Registration", "g" if reg else "a", (f"NCAA ID {j.get('ncaaId')}" if j.get("ncaaId") else "Registered") if reg else "NCAA / NAIA registration pending"))
    p, f = doc_ok(j, "passport"), doc_ok(j, "funds")
    it.append(("Passport & funds", "g" if p and f else ("a" if p or f else "r"), "Passport and proof of funds ready" if p and f else ("Passport ready" if p else ("Proof of funds ready" if f else "To be provided"))))
    allc = "r" if any(x[1] == "r" for x in it) else ("a" if any(x[1] == "a" for x in it) else "g")
    return allc, it
LZ = {"g": "Green", "a": "Amber", "r": "Red"}

CSS = """
@font-face{font-family:Graduate;src:url(data:font/woff2;base64,@@grad@@) format('woff2')}
@font-face{font-family:Oswald;font-weight:500;src:url(data:font/woff2;base64,@@osw5@@) format('woff2')}
@font-face{font-family:Oswald;font-weight:600;src:url(data:font/woff2;base64,@@osw6@@) format('woff2')}
@font-face{font-family:Archivo;font-weight:400;src:url(data:font/woff2;base64,@@arc4@@) format('woff2')}
@font-face{font-family:Archivo;font-weight:600;src:url(data:font/woff2;base64,@@arc6@@) format('woff2')}
@page{size:Letter;margin:0}
*{box-sizing:border-box}
:root{--ink:#0d0d10;--blue:#5070f0;--blue-d:#3a56d4;--soft:#eef2ff;--line:#dfe3ee;--muted:#5d6272}
html,body{margin:0;font:10.5pt/1.45 Archivo,sans-serif;color:var(--ink);-webkit-print-color-adjust:exact;print-color-adjust:exact}
a{color:inherit;text-decoration:none}
.page{width:8.5in;height:11in;position:relative;overflow:hidden;page-break-after:always;padding:0.55in 0.6in 0.75in}
.page:last-child{page-break-after:auto}
.foot{position:absolute;left:.6in;right:.6in;bottom:.35in;display:flex;justify-content:space-between;align-items:center;font-size:8pt;color:var(--muted);border-top:1px solid var(--line);padding-top:8px}
.foot img{height:22px}
.foot-c{justify-content:center}.foot-c img{height:44px}.foot a{color:var(--blue-d);font-weight:600}
h1,h2,h3{margin:0;font-weight:400}
.slab{font-family:Graduate,serif;text-transform:uppercase}
.label{font:600 7.5pt Oswald,sans-serif;letter-spacing:.12em;text-transform:uppercase;color:var(--muted)}
/* cover */
.cover-top{display:flex;justify-content:space-between;align-items:flex-start}
.cover-top img{height:92px}
.date{font:500 9pt Oswald;letter-spacing:.1em;text-transform:uppercase;color:var(--muted);text-align:right}
.hero{margin-top:.45in;background:var(--ink);color:#fff;border-left:10px solid var(--blue);padding:26px 28px}
.hero h1{font:400 30pt/1.05 Graduate,serif;text-transform:uppercase}
.hero p{margin:10px 0 0;color:#c9cfe6;font-size:11pt}
.hero b{color:#fff}
.needs{margin-top:26px;display:grid;gap:16px}
.need h2{font:400 13pt Graduate,serif;text-transform:uppercase;display:flex;align-items:baseline;gap:10px;border-bottom:2px solid var(--ink);padding-bottom:5px}
.need h2 small{font:600 8.5pt Archivo;color:var(--muted);text-transform:none}
.prow{display:grid;grid-template-columns:16px 1.8fr .7fr .9fr 1fr .7fr 18px;gap:10px;align-items:center;padding:8px 4px;border-bottom:1px solid var(--line)}
.prow b{font-weight:600}.prow .go{color:var(--blue-d);font-weight:600;text-align:right}
.empty{color:var(--muted);font-style:italic;padding:8px 4px}
.contact{position:absolute;left:.6in;right:.6in;bottom:.85in;display:flex;justify-content:space-between;align-items:center;gap:16px;background:var(--soft);border-radius:10px;padding:14px 18px}
.contact b{font:400 11pt Graduate;text-transform:uppercase;display:block}
.btns{display:flex;gap:8px;flex-wrap:wrap}
.btn{display:inline-block;background:var(--blue);color:#fff;font:600 9pt Archivo;padding:7px 13px;border-radius:6px}
.btn.dark{background:var(--ink)}
/* player v2 */
.top{display:grid;grid-template-columns:2.25in 1fr;gap:18px;align-items:stretch}
.photo{height:2.85in;border-radius:10px;overflow:hidden;background:linear-gradient(160deg,#1d2340,#0b0d16);border:3px solid var(--blue);display:grid;place-items:center;position:relative}
.photo img{width:100%;height:100%;object-fit:cover;object-position:50% 15%}
.photo .ph-empty{text-align:center;color:#8fa6ff;font:600 8pt Oswald;letter-spacing:.14em;text-transform:uppercase}
.photo .ph-empty b{display:block;font:400 34pt Graduate;color:#5f74c9;letter-spacing:0;margin-bottom:4px}
.idcard{display:flex;flex-direction:column;gap:12px;min-width:0}
.idband{background:var(--ink);color:#fff;border-left:10px solid var(--blue);padding:16px 20px}
.idband h1{font:400 24pt/1.05 Graduate,serif;text-transform:uppercase}
.idband .sub{margin-top:6px;color:#c9cfe6;font-size:10pt}.idband .sub b{color:#fff}
.facts3{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;flex:1}
.vids{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:14px}
.vid{display:grid;grid-template-columns:44px 1fr;gap:12px;align-items:center;border-radius:10px;padding:12px 14px;background:var(--ink);color:#fff;border-left:6px solid var(--blue)}
.vid.off{background:var(--soft);color:var(--ink);border-left-color:#b9c4ef}
.vid .play{width:44px;height:44px;border-radius:50%;background:var(--blue);display:grid;place-items:center;font-size:15pt;color:#fff}
.vid.off .play{background:#c6cff3}
.vid b{font:400 11.5pt Graduate;text-transform:uppercase;display:block}
.vid span{font-size:8.5pt;color:#b8bfd6}.vid.off span{color:var(--muted)}
/* player */
.band{display:grid;grid-template-columns:1fr auto;gap:20px;align-items:center;background:var(--ink);color:#fff;border-left:10px solid var(--blue);padding:20px 24px;margin:0 -.0in}
.band h1{font:400 26pt/1.05 Graduate,serif;text-transform:uppercase}
.band .sub{margin-top:6px;color:#c9cfe6;font-size:10.5pt}
.band .sub b{color:#fff}
.ph{width:112px;height:112px;border-radius:50%;overflow:hidden;background:#1d2340;display:grid;place-items:center;border:3px solid var(--blue);font:400 30pt Graduate;color:#8fa6ff}
.ph img{width:100%;height:100%;object-fit:cover;object-position:50% 15%}
.facts{display:grid;grid-template-columns:repeat(6,1fr);gap:8px;margin-top:16px}
.fact{border:1px solid var(--line);border-radius:8px;padding:8px 10px}
.fact .v{font:400 13pt Graduate;margin-top:2px;white-space:nowrap}
.fact .s{font-size:8pt;color:var(--muted)}
.stats{display:grid;grid-template-columns:repeat(6,1fr);gap:0;margin-top:14px;background:var(--blue);color:#fff;border-radius:8px;overflow:hidden}
.stat{padding:10px 8px;text-align:center;border-right:1px solid rgba(255,255,255,.25)}.stat:last-child{border-right:0}
.stat .v{font:400 18pt Graduate}.stat .l{font:600 7.5pt Oswald;letter-spacing:.12em;opacity:.85}
.ctx{margin-top:6px;font-size:8.5pt;color:var(--muted)}
.cols{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-top:16px}
.box{border:1px solid var(--line);border-radius:10px;padding:12px 14px}
.box h3{font:400 10.5pt Graduate;text-transform:uppercase;margin-bottom:8px;display:flex;justify-content:space-between;align-items:center}
.kv{display:grid;grid-template-columns:42% 58%;row-gap:5px;font-size:9.5pt}.kv span{color:var(--muted)}
.el{display:grid;grid-template-columns:12px 1fr;gap:3px 8px;align-items:center;font-size:9pt;margin-bottom:6px}
.el small{grid-column:2;color:var(--muted);font-size:8pt;margin-top:-2px}
.dot{width:11px;height:11px;border-radius:50%}.dot.g{background:#1f9d55}.dot.a{background:#e3a008}.dot.r{background:#d64541}
.overall{display:inline-flex;align-items:center;gap:6px;font:600 8.5pt Archivo;padding:3px 9px;border-radius:99px;background:var(--soft);text-transform:none}
.video{display:flex;gap:10px;margin-top:16px;align-items:center}
.video .btn{font-size:10pt;padding:9px 16px}
"""

def player_page(j, need, coach_last, agent, logo):
    ac, items = elig(j)
    a = age(j.get("nascimento"))
    dob = j.get("nascimento") or ""
    pos = " / ".join([POS_EN.get(x, x) for x in [j.get("posicao"), j.get("posicao2")] if x])
    sub = " · ".join(x for x in [f"<b>{E(pos)}</b>" if pos else "", E(j.get("nacionalidade")), f"Available {E(j.get('semestre') or 'Fall')} {E(j.get('anoEntrada'))}" if j.get("anoEntrada") else ""] if x)
    foto = j.get("_foto_data")
    ph = f'<img src="{foto}">' if foto else E("".join(w[0] for w in (j.get("nome") or "?").split()[:2]).upper())
    fact = lambda l, v, s="": f'<div class="fact"><div class="label">{l}</div><div class="v">{v}</div><div class="s">{s}</div></div>'
    ht, ws, wt = num(j.get("altura")), num(j.get("envergadura")), num(j.get("peso"))
    facts = "".join([
        fact("Height", f"{feet(ht)}" if ht else "—", f"{int(ht)} cm" if ht else ""),
        fact("Wingspan", f"{feet(ws)}" if ws else "—", f"{int(ws)} cm" if ws else ""),
        fact("Weight", f"{round(wt*2.20462)} lb" if wt else "—", f"{int(wt)} kg" if wt else ""),
        fact("Age", str(a) if a is not None else "—", ("DOB " + "/".join(reversed(dob.split("-")))) if dob else ""),
        fact("Hand", E(j.get("mao")) or "—"),
        fact("Class", E(j.get("anoEntrada")) or "—", E(j.get("semestre") or "Fall") + " enrollment" if j.get("anoEntrada") else ""),
    ])
    pct = lambda v: f"{num(v):.0f}%" if num(v) is not None else "—"
    stats = "".join(f'<div class="stat"><div class="v">{v}</div><div class="l">{l}</div></div>' for l, v in [
        ("GP", E(int(num(j.get("jogos")))) if num(j.get("jogos")) is not None else "—"), ("PPG", f1(j.get("pts"))), ("RPG", f1(j.get("reb"))),
        ("APG", f1(j.get("ast"))), ("FG%", pct(j.get("fgp"))), ("3PT%", pct(j.get("tpp")))])
    ctx = " · ".join(E(x) for x in [j.get("clube"), j.get("liga")] if x) or "Team to be confirmed"
    vids = [(u, t) for u, t in [(safe_url(j.get("video")), "▶ Watch highlights"), (safe_url(j.get("videoFull")), "▶ Full game")] if u]
    video = ('<div class="video">' + "".join(f'<a class="btn{" dark" if i else ""}" href="{E(u)}">{t}</a>' for i, (u, t) in enumerate(vids)) + "</div>") if vids else '<div class="video"><span class="label">Video available on request</span></div>'
    els = "".join(f'<div class="el"><span class="dot {c}"></span><b>{E(l)}</b><small>{E(t)}</small></div>' for l, c, t in items)
    grad = {"done": "Graduated", "final": "Final year", "not": "Not yet"}.get(j.get("gradStatus") or "", "—")
    kv = lambda rows: '<div class="kv">' + "".join(f"<span>{k}</span><b>{v}</b>" for k, v in rows) + "</div>"
    acad = kv([("High school", grad + (f" ({E(j.get('gradYear'))})" if j.get("gradYear") else "")),
               ("GPA (US scale)", E(j.get("gpaUS")) or "—"), ("Local grades", E(j.get("gpa")) or "—"),
               ("English", (E(j.get("engTest")) + " " + E(j.get("engScore"))) if j.get("engScore") else "—"),
               ("SAT / ACT", E(j.get("satact")) or "—"), ("Intended major", E(j.get("curso")) or "—")])
    bg = kv([("Current team", E(j.get("clube")) or "—"), ("League", E(j.get("liga")) or "—"),
             ("National team", E(j.get("selecao")) or "—"), ("Injuries", E(j.get("lesoes")) or "None reported"),
             ("Reference", (E(j.get("refNome")) + (f" · {E(j.get('refContacto'))}" if j.get("refContacto") else "")) if j.get("refNome") else "Available on request")])
    photo = f'<img src="{foto}">' if foto else '<div class="ph-empty"><b>' + E("".join(w[0] for w in (j.get("nome") or "?").split()[:2]).upper()) + '</b>Photo</div>'
    def vid(u, title):
        if not yt(u): raise SystemExit(f"MISSING YOUTUBE LINK: {j.get('nome')} · {title}")
        return f'<a class="vid" href="{E(u)}"><span class="play">▶</span><div><b>{title}</b><span>Watch on YouTube</span></div></a>'
    vids = vid(safe_url(j.get("video")), "Season highlights") + vid(safe_url(j.get("videoFull")), "Full game")
    return f"""<section class="page" id="p-{E(j.get('id'))}">
  <div class="top">
    <div class="photo">{photo}</div>
    <div class="idcard">
      <div class="idband"><div class="label" style="color:#8fa6ff">{E(need)}</div><h1>{E(j.get('nome'))}</h1><div class="sub">{sub}</div></div>
      <div class="facts3">{facts}</div>
    </div>
  </div>
  <div class="stats">{stats}</div>
  <div class="ctx">Per game, current season · {ctx}</div>
  <div class="vids">{vids}</div>
  <div class="cols">
    <div class="box"><h3>Eligibility <span class="overall"><span class="dot {ac}"></span>{LZ[ac]}</span></h3>{els}</div>
    <div style="display:grid;gap:16px"><div class="box"><h3>Academics</h3>{acad}</div><div class="box"><h3>Background</h3>{bg}</div></div>
  </div>
  <div class="foot foot-c"><img src="{logo}"></div>
</section>"""

def build_html(d):
    logo = "data:image/png;base64," + b64(os.path.join(HERE, "logo.png"))
    f = lambda p: b64(os.path.join(FONTS, p))
    css = CSS
    for k, v in {"grad": "graduate/files/graduate-latin-400-normal.woff2", "osw5": "oswald/files/oswald-latin-500-normal.woff2",
                 "osw6": "oswald/files/oswald-latin-600-normal.woff2", "arc4": "archivo/files/archivo-latin-400-normal.woff2",
                 "arc6": "archivo/files/archivo-latin-600-normal.woff2"}.items(): css = css.replace("@@"+k+"@@", f(v))
    c, agent = d["coach"], d.get("agent", {})
    last = (c.get("nome") or "").split()[-1] if c.get("nome") else ""
    date = datetime.date.fromisoformat(d.get("date") or datetime.date.today().isoformat()).strftime("%B %-d, %Y")
    needs_html = ""
    for n in d["needs"]:
        rows = "".join(f"""<a class="prow" href="#p-{E(j.get('id'))}"><span class="dot {elig(j)[0]}"></span><b>{E(j.get('nome'))}</b><span>{E(j.get('posicao'))}</span>
          <span>{feet(j.get('altura')) or '—'} · {E(j.get('altura') or '')}{' cm' if j.get('altura') else ''}</span><span>{E(j.get('nacionalidade')) or '—'}</span><span>{f1(j.get('pts'))} PPG</span><span class="go">→</span></a>""" for j in n["players"])
        cnt = len(n["players"])
        needs_html += f'<div class="need"><h2>{E(n["label"])} <small>{cnt} prospect{"s" if cnt != 1 else ""}</small></h2>{rows or "<div class=empty>No prospects for this need yet.</div>"}</div>'
    wa = re.sub(r"\D", "", agent.get("phone") or "")
    btns = (f'<a class="btn" href="mailto:{E(agent.get("email"))}">Email</a>' if agent.get("email") else "") + (f'<a class="btn dark" href="https://wa.me/{wa}">WhatsApp</a>' if wa else "")
    cover = f"""<section class="page" id="needs">
  <div class="cover-top"><img src="{logo}"><div class="date">Prospect report<br>{E(date)}</div></div>
  <div class="hero"><h1>Prospects for<br>{E(c.get('universidade') or c.get('nome'))}</h1>
    <p>Prepared for <b>Coach {E(last)}</b>{' · ' + E(c.get('divisao')) if c.get('divisao') else ''}{' · ' + ("Women's" if c.get('genero') == 'F' else "Men's") + ' basketball'}. Tap a player to open the profile.</p></div>
  <div class="needs">{needs_html}</div>
  <div class="contact"><div><b>{E(agent.get('name'))}</b><span>{E(agent.get('role'))}</span><br><span style="color:var(--muted)">{E(agent.get('email'))}{' · ' + E(agent.get('phone')) if agent.get('phone') else ''}</span></div><div class="btns">{btns}</div></div>
  <div class="foot"><img src="{logo}"><span>Eligibility colours: <span class="dot g" style="display:inline-block;vertical-align:-1px"></span> ready · <span class="dot a" style="display:inline-block;vertical-align:-1px"></span> in progress · <span class="dot r" style="display:inline-block;vertical-align:-1px"></span> missing</span><span>Hoopticket College</span></div>
</section>"""
    pages = "".join(player_page(j, n["label"], last, agent, logo) for n in d["needs"] for j in n["players"])
    return f"<!DOCTYPE html><html><head><meta charset='utf-8'><style>{css}</style></head><body>{pages}</body></html>"

async def main(inp, out):
    d = json.load(open(inp))
    h = build_html(d)
    open(out.replace(".pdf", ".html"), "w").write(h)
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome")
        pg = await b.new_page()
        await pg.set_content(h, wait_until="load")
        await pg.pdf(path=out, format="Letter", print_background=True, prefer_css_page_size=True)
        await b.close()

if __name__ == "__main__":
    asyncio.run(main(sys.argv[1], sys.argv[2]))
