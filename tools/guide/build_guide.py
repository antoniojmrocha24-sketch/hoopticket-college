import base64, os, asyncio
from playwright.async_api import async_playwright
H = os.path.dirname(os.path.abspath(__file__))
F = "/home/claude/pdf/node_modules/@fontsource/"
b = lambda p: base64.b64encode(open(p, "rb").read()).decode()
img = lambda n: f'<img class="shot" src="data:image/jpeg;base64,{b(os.path.join(H, n + ".jpg"))}">'
LOGO = "data:image/png;base64," + b("/home/claude/pdf/logo.png")

css = """
@font-face{font-family:Graduate;src:url(data:font/woff2;base64,%s)}
@font-face{font-family:Oswald;font-weight:600;src:url(data:font/woff2;base64,%s)}
@font-face{font-family:Archivo;font-weight:400;src:url(data:font/woff2;base64,%s)}
@font-face{font-family:Archivo;font-weight:600;src:url(data:font/woff2;base64,%s)}
""" % (b(F+"graduate/files/graduate-latin-400-normal.woff2"), b(F+"oswald/files/oswald-latin-600-normal.woff2"),
       b(F+"archivo/files/archivo-latin-400-normal.woff2"), b(F+"archivo/files/archivo-latin-600-normal.woff2")) + """
@page{size:Letter;margin:0}
*{box-sizing:border-box}
:root{--ink:#0d0d10;--blue:#5070f0;--soft:#eef2ff;--line:#dfe3ee;--muted:#5d6272;--g:#1f9d55;--a:#e3a008;--r:#d64541}
body{margin:0;font:10.5pt/1.5 Archivo,sans-serif;color:var(--ink);-webkit-print-color-adjust:exact;print-color-adjust:exact}
.page{width:8.5in;height:11in;position:relative;overflow:hidden;page-break-after:always;padding:.6in .65in .8in}
.page:last-child{page-break-after:auto}
.foot{position:absolute;left:.65in;right:.65in;bottom:.35in;display:flex;justify-content:space-between;align-items:center;border-top:1px solid var(--line);padding-top:8px;font:600 8pt Oswald;letter-spacing:.12em;text-transform:uppercase;color:var(--muted)}
.foot img{height:26px}
h1{font:400 30pt/1.05 Graduate;text-transform:uppercase;margin:0}
h2{font:400 19pt/1.1 Graduate;text-transform:uppercase;margin:0 0 4px;display:flex;align-items:center;gap:12px}
h2 .n{display:inline-grid;place-items:center;width:34px;height:34px;border-radius:8px;background:var(--blue);color:#fff;font:400 15pt Graduate}
h3{font:400 11.5pt Graduate;text-transform:uppercase;margin:16px 0 6px}
p{margin:0 0 8px}
.lead{font-size:11.5pt;color:#2a2d36;margin-bottom:14px}
.shot{width:100%;border:1px solid var(--line);border-radius:10px;box-shadow:0 6px 18px rgba(13,13,16,.10);display:block;margin:10px 0 14px}
.shot.half{max-height:3.6in;object-fit:cover;object-position:top}
ul,ol{margin:0 0 8px;padding-left:18px}li{margin:3px 0}
.two{display:grid;grid-template-columns:1fr 1fr;gap:18px}
.box{border:1px solid var(--line);border-radius:10px;padding:12px 14px}
.who{display:inline-block;font:600 7.5pt Oswald;letter-spacing:.1em;text-transform:uppercase;padding:2px 8px;border-radius:99px;margin-right:6px;vertical-align:1px}
.w-a{background:var(--ink);color:#fff}.w-i{background:var(--blue);color:#fff}.w-c{background:#e9ecf5;color:var(--ink);border:1px solid var(--line)}
.dot{display:inline-block;width:11px;height:11px;border-radius:50%;vertical-align:-1px;margin-right:6px}.g{background:var(--g)}.a{background:var(--a)}.r{background:var(--r)}
table{width:100%;border-collapse:collapse;font-size:9.5pt}th{font:600 7.5pt Oswald;letter-spacing:.1em;text-transform:uppercase;color:var(--muted);text-align:left;padding:6px 8px;border-bottom:2px solid var(--ink)}
td{padding:7px 8px;border-bottom:1px solid var(--line);vertical-align:top}
.hero{background:var(--ink);color:#fff;border-left:12px solid var(--blue);padding:30px 32px;margin-top:.5in}
.hero p{color:#c9cfe6;font-size:12pt;margin-top:12px}
/* flow */
.flow{display:grid;gap:0;margin-top:10px}
.st{display:grid;grid-template-columns:44px 1fr;gap:14px;align-items:start;position:relative;padding-bottom:7px}
.st .k{width:44px;height:44px;border-radius:50%;background:var(--blue);color:#fff;display:grid;place-items:center;font:400 15pt Graduate;position:relative;z-index:1}
.st:not(:last-child)::before{content:"";position:absolute;left:21px;top:44px;bottom:0;width:2px;background:var(--line)}
.st .c{border:1px solid var(--line);border-radius:10px;padding:7px 12px}
.st .c > b{font:400 10.5pt Graduate;text-transform:uppercase}
.st .c p{margin:3px 0 0;font-size:9.5pt}
.loop{margin:2px 0 12px 58px;border:1.5px dashed var(--blue);border-radius:10px;padding:8px 12px;font-size:9pt;background:var(--soft)}
.cmd{display:inline-block;background:var(--ink);color:#fff;font:600 9.5pt Archivo;padding:5px 10px;border-radius:6px}
.cover{padding:0 0 .9in;background:#fff;display:flex;flex-direction:column;justify-content:center;gap:.45in}
.cv-top{display:flex;justify-content:center}
.cv-top img{height:190px}
.cv-band{background:var(--ink);color:#fff;border-left:16px solid var(--blue);margin:0 .7in;padding:.7in .6in .65in}
.cv-kick{font:600 10pt Oswald;letter-spacing:.2em;text-transform:uppercase;color:#8fa6ff}
.cv-title{font:400 56pt/1.02 Graduate;text-transform:uppercase;margin:14px 0 0}
.cv-sub{color:#c9cfe6;font-size:13pt;line-height:1.45;margin:20px 0 0;max-width:5.2in}
.cv-steps{display:grid;grid-template-columns:repeat(4,1fr);gap:0;margin:0 .7in;border-top:3px solid var(--ink)}
.cv-steps div{padding:14px 12px 0 0;display:grid;gap:4px}
.cv-steps div+div{padding-left:14px;border-left:1px solid var(--line)}
.cv-steps b{font:400 14pt Graduate;text-transform:uppercase;color:var(--blue)}
.cv-steps span{font-size:10.5pt;color:var(--muted)}
.cv-foot{position:absolute;left:.7in;right:.7in;bottom:.45in;display:flex;justify-content:space-between;border-top:1px solid var(--line);padding-top:10px;font:600 9pt Oswald;letter-spacing:.16em;text-transform:uppercase;color:var(--muted)}
.note{background:var(--soft);border-left:4px solid var(--blue);padding:10px 12px;border-radius:6px;font-size:9.5pt;margin:10px 0}
"""
foot = lambda n: f'<div class="foot"><img src="{LOGO}"><span>Recruiting dashboard guide</span><span>{n}</span></div>'

pages = [
f"""<section class="page cover">
<div class="cv-top"><img src="{LOGO}"></div>
<div class="cv-band">
  <div class="cv-kick">Hoopticket College</div>
  <h1 class="cv-title">Recruiting<br>dashboard</h1>
  <p class="cv-sub">How we find the right players for every college coach, from the first contact to arrival on campus.</p>
</div>
<div class="cv-steps">
  <div><b>Players</b><span>profiles, videos, documents</span></div>
  <div><b>Coaches</b><span>needs, contacts, deadlines</span></div>
  <div><b>Proposals</b><span>Final OK, PDF, email</span></div>
  <div><b>Placement</b><span>from commitment to arrival</span></div>
</div>
<div class="cv-foot"><span>Team guide</span><span>December 2026</span></div>
</section>""",
f"""<section class="page">
<h2><span class="n">1</span>The flow, from coach to arrival</h2>
<p class="lead">The interns do the work and every action is logged automatically. António has three checkpoints: the review of the work, the Final OK and the draft.</p>
<div class="flow">
<div class="st"><div class="k">1</div><div class="c"><span class="who w-i">Interns</span><b>Add or update players</b><p>Profile, stats, photo, both YouTube links and documents. The eligibility light updates as you type.</p></div></div>
<div class="st"><div class="k">2</div><div class="c"><span class="who w-i">Interns</span><b>Add the coach and log every contact</b><p><b>+ Log contact</b> for each message, call or email, always with the next step and its date. After the first email, the next step is the call.</p></div></div>
<div class="st"><div class="k">3</div><div class="c"><span class="who w-i">Interns</span><b>Enter the coach's needs and school info</b><p>One need per position, each with its own criteria; scholarships, spots, min. GPA and cost in the coach.</p></div></div>
<div class="st"><div class="k">4</div><div class="c"><span class="who w-a">António</span><b>Review the work</b><p>The <b>Team</b> tab, visible only to António, shows what each person did and whether every next step met its deadline.</p></div></div>
<div class="st"><div class="k">5</div><div class="c"><span class="who w-a">António</span><b>Final OK</b><p>Once every listed player has both YouTube links. The coach moves to <i>Players proposed</i>.</p></div></div>
<div class="st"><div class="k">6</div><div class="c"><span class="who w-a">António</span><b>PDF and Gmail draft</b><p>One page per player and a draft addressed to the coach. The coach shows <b>✓ Draft ready</b>.</p></div></div>
<div class="st"><div class="k">7</div><div class="c"><span class="who w-i">Interns</span><b>Send, record, follow up</b><p>Send the email, log <b>Email sent</b> with the next step, <b>Mark as sent</b> each player. If the coach declines a player, log <b>Player declined</b> and propose another: a new round starts.</p></div></div>
<div class="st"><div class="k">8</div><div class="c"><span class="who w-i">Interns</span><b>Placement until arrival</b><p>When a coach commits, the player's <b>Placement</b> checklist runs from application to arrival, with a date for every step.</p></div></div>
</div>
{foot(1)}</section>""",

f"""<section class="page">
<h2><span class="n">2</span>Overview</h2>
<p class="lead">The start screen: what needs attention today.</p>
{img("overview")}
<table><tr><td style="width:28%"><b>Players</b> tile</td><td>Tap it to open the count per position (PG, SG, SF, PF, C); tap a position to see those players.</td></tr>
<tr><td><b>Open needs</b></td><td>Needs from coaches that are not filled yet.</td></tr>
<tr><td><b>Follow-ups due</b></td><td>Next steps due today or overdue. The <b>Follow-ups</b> list shows every coach's next step, overdue first.</td></tr>
<tr><td><b>Coach needs</b></td><td>How many of our players match each coach right now.</td></tr>
<tr><td><b>Placements</b></td><td>Committed players and their next step until arrival.</td></tr></table>
{foot(2)}</section>""",

f"""<section class="page">
<h2><span class="n">3</span>Players</h2>
<p class="lead">Players are grouped by position. The dot on each card is the eligibility light; "Sent" shows how many coaches have received the player.</p>
{img("players")}
<h3>What every profile needs before it can go to a coach</h3>
<div class="two"><ul>
<li>Name, position, date of birth, nationality</li><li>Height, wingspan and weight in cm / kg</li><li>A photo (upload in the profile)</li><li>Current team, league and per-game stats</li></ul>
<ul><li><b>Season highlights</b> YouTube link</li><li><b>Full game</b> YouTube link</li><li>Academics (with US GPA), English test, club and amateurism answers</li><li>Reference: current coach and contact</li></ul></div>
<div class="note">Only youtube.com or youtu.be links are accepted. The PDF buttons open those videos directly, so a player without both links cannot get a Final OK.</div>
{foot(3)}</section>""",

f"""<section class="page">
<h2><span class="n">4</span>Profile, documents, eligibility</h2>
{img("profile")}
<div class="two">
<div><h3>Eligibility light</h3>
<p>Six checks, recalculated live: Academics, English, Amateurism, Club, Registration, Passport &amp; funds. The overall colour is the worst of the six.</p>
<p><span class="dot g"></span><b>Green</b> ready &nbsp; <span class="dot a"></span><b>Amber</b> in progress &nbsp; <span class="dot r"></span><b>Red</b> missing</p>
<p>The most sensitive check is <b>Amateurism</b>: any club payment beyond expenses turns it red and needs a review before a school commits.</p></div>
<div><h3>Documents checklist</h3>
<p>20 documents in five groups (academic, English, immigration &amp; finances, amateurism &amp; club, medical). Each has a status:</p>
<p><b>Missing → Requested → Received → Verified</b>, or <b>Not needed</b>.</p>
<p>Uploading a file marks it <b>Received</b>. Set <b>Verified</b> only after checking it. Always tap <b>Save</b>.</p></div></div>
{foot(4)}</section>""",

f"""<section class="page">
<h2><span class="n">5</span>Coaches at a glance</h2>
<p class="lead">Each coach shows its stage in blue, its college and a traffic light. Red coaches sit at the top, so the ones that need attention are always first.</p>
{img("coaches")}
<table><tr><th style="width:24%">Light</th><th>Meaning</th></tr>
<tr><td><span class="dot r"></span><b>Red</b></td><td>No contact yet, next step overdue, or more than 14 days without contact.</td></tr>
<tr><td><span class="dot a"></span><b>Amber</b></td><td>Next step today or within 2 days, or last contact more than 7 days ago.</td></tr>
<tr><td><span class="dot g"></span><b>Green</b></td><td>On track, or the coach has committed.</td></tr>
<tr><td><span class="dot" style="background:#9aa0ae"></span><b>Grey</b></td><td>Closed: the coach is not recruiting from us.</td></tr></table>
<p style="margin-top:8px">Use the <b>stage</b> filter above the list to see only coaches at one stage. The <b>School</b> line under the coach shows scholarships, open spots, min. GPA, cost and the application deadline.</p>
{foot(5)}</section>""",

f"""<section class="page">
<h2><span class="n">6</span>Inside a coach: pipeline and contacts</h2>
<p class="lead">Tap the stage line to open the full pipeline: the stage bar and every contact, with who made it and when.</p>
{img("pipeline")}
<p><b>Stages:</b> Lead → First contact → First call → Needs received → Players proposed → Email sent → Coach feedback → Visit / offer → Committed → Closed</p>
<div class="two"><div><h3>Log contact</h3><ul>
<li>Type, date and what happened in one or two lines.</li>
<li><b>Next step and its date are mandatory.</b> Suggested: after the first contact the <b>call</b>, then needs, email, feedback.</li>
<li>The date is the deadline: the Team tab checks it was met.</li></ul></div>
<div><h3>Stages move by themselves</h3><ul>
<li>A call moves the coach to <i>First call</i>, an email to <i>Email sent</i>, feedback or a declined player to <i>Coach feedback</i>, the Final OK to <i>Players proposed</i>.</li>
<li><b>Player declined → new round:</b> the player leaves that coach's matches; the next proposal brings the coach back to <i>Players proposed</i>, shown as <i>Round 2</i>.</li></ul></div></div>
{foot(6)}</section>""",

f"""<section class="page">
<h2><span class="n">7</span>Needs and criteria</h2>
<p class="lead">A coach can ask for several players. Each request is a <b>need</b> with its own criteria, so a point guard and a center are never judged by the same height or stats.</p>
{img("criteria")}
<ol><li><b>+ Add need</b> for each position. Name it if useful, e.g. "Starting point guard".</li>
<li>Each need shows a one-line summary. Tap <b>Edit criteria</b> to change it and <b>Done</b> to close.</li>
<li>Fill in only what the coach asked: positions, nationalities, height, wingspan, age, PPG / APG / RPG, FG% / 3PT%, enrollment year, eligibility, English score.</li>
<li>The school's <b>min. GPA</b> also filters: players below it, or without a US GPA, move to <b>One criterion away</b> with the reason.</li>
<li><b>Mark as filled</b> when the coach commits, so the need stops counting.</li></ol>
{foot(7)}</section>""",

f"""<section class="page">
<h2><span class="n">8</span>Final OK and the email</h2>
{img("finalok")}
<div class="two"><div><h3>Final OK</h3>
<p><span class="who w-a">António</span> Shows the players per open need. Players missing a YouTube link are flagged in red and the button stays blocked until they are fixed.</p>
<p>After confirming, the coach shows <b>✓ Final OK</b> and moves to <i>Players proposed</i>; once the draft exists it shows <b>✓ Draft ready</b>.</p></div>
<div><h3>Draft and send</h3>
<p><span class="who w-a">António</span> prepares the PDF and the Gmail draft: one page per player with photo, measurements, stats, Season highlights and Full game buttons, eligibility, academics and background.</p>
<p><span class="who w-i">Interns</span> send it, log <b>Email sent</b> with the next step and its date, and tap <b>Mark as sent</b> on each player.</p></div></div>
{foot(8)}</section>""",

f"""<section class="page">
<h2><span class="n">9</span>Placement: from commitment to arrival</h2>
<p class="lead">When a coach commits, open the player and link the coach in <b>Placement</b>. Eleven steps, each with a status and a date.</p>
{img("placement")}
<div class="two"><div><h3>The eleven steps</h3>
<p>Application submitted · Admission decision · Scholarship / athletic agreement · Eligibility certified (NCAA / NAIA) · I-20 issued · SEVIS fee paid · Visa appointment · Visa approved · Flight booked · Housing arranged · Arrival / report date</p></div>
<div><h3>Where it shows</h3><ul>
<li>On the coach: <b>Committed players</b> with progress (e.g. 3/11) and the next step.</li>
<li>On the overview: <b>Placements</b>, red when a step is overdue, amber within 7 days or with no date.</li>
<li>In the daily email to António.</li></ul></div></div>
{foot(9)}</section>""",

f"""<section class="page">
<h2><span class="n">10</span>Team: work and deadlines</h2>
<p class="lead"><span class="who w-a">António only</span> The Team tab is hidden from everyone else. Nobody fills in a timesheet: every action in the dashboard is logged automatically.</p>
{img("team")}
<div class="two"><div><h3>Per person</h3><ul>
<li><b>% on time:</b> every logged contact closes the previous next step; done on or before its date counts as on time.</li>
<li>Actions this week and <b>overdue now</b>.</li>
<li>Tap a person to see only their work.</li></ul></div>
<div><h3>Review</h3><ul>
<li>Each action: what changed, <b>On time / Late</b> for contacts, and <b>Approve</b> or <b>Request changes</b> with a comment.</li>
<li><b>Overdue now</b>: next steps past their date and who owns them.</li>
<li><b>Deadlines met</b>: latest steps done against their date.</li></ul></div></div>
{foot(10)}</section>""",

f"""<section class="page">
<h2><span class="n">11</span>House rules</h2>
<table><tr><th style="width:50%">Do</th><th>Don't</th></tr>
<tr><td>Log every contact with a coach the same day, with the next step and its date.</td><td>Don't skip the call after the first email.</td></tr>
<tr><td>Meet every next-step date, or log the contact and set a new one.</td><td>Don't let a coach go red.</td></tr>
<tr><td>Fill in heights, wingspans and weights in cm / kg; the PDF converts to feet and pounds.</td><td>Don't put links other than YouTube in the video fields.</td></tr>
<tr><td>Upload documents as PDF or photo and set the status.</td><td>Don't mark a document Verified unless you checked it.</td></tr>
<tr><td>Write in English everywhere: profiles, contacts, notes.</td><td>Don't change a coach's needs beyond what the coach asked.</td></tr>
<tr><td>Confirm amateurism answers with the player in writing.</td><td>Don't promise a coach anything that is not in the PDF.</td></tr>
<tr><td>Start each day with the red coaches.</td><td>Don't send a coach email before the Final OK and António's draft.</td></tr></table>
<div class="note">Questions about a player's eligibility, documents or a coach's request go to António before anything changes.</div>
{foot(11)}</section>""",
]
html = f"<!DOCTYPE html><html><head><meta charset='utf-8'><style>{css}</style></head><body>{''.join(pages)}</body></html>"
open(os.path.join(H, "guide.html"), "w").write(html)

async def main():
    async with async_playwright() as p:
        br = await p.chromium.launch(executable_path="/usr/bin/google-chrome")
        pg = await br.new_page(); await pg.set_content(html, wait_until="load")
        await pg.pdf(path=os.path.join(H, "Hoopticket-College_Dashboard-Guide.pdf"), format="Letter", print_background=True, prefer_css_page_size=True)
        await br.close()
asyncio.run(main())
