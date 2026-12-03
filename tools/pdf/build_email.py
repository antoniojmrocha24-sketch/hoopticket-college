"""Gmail draft text for a coach. Usage: python3 build_email.py input.json  -> prints JSON {subject, html, text}
The HTML expects the PDF as attachment 0 and the logo as inline attachment 1 (cid:att1)."""
import sys, json, html
E = lambda v: html.escape("" if v is None else str(v))
POS_EN = {"PG": "Point Guard", "SG": "Shooting Guard", "SF": "Small Forward", "PF": "Power Forward", "C": "Center"}

def feet(cm):
    try:
        i = round(float(cm) / 2.54); return f"{i // 12}'{i % 12}\""
    except Exception: return ""

def line(j):
    bits = [POS_EN.get(j.get("posicao"), j.get("posicao") or ""), feet(j.get("altura")), j.get("nacionalidade") or ""]
    if j.get("pts") not in (None, ""): bits.append(f"{float(j['pts']):.1f} PPG")
    if j.get("anoEntrada"): bits.append(f"available {j.get('semestre') or 'Fall'} {j['anoEntrada']}")
    return " · ".join(b for b in bits if b)

def build(d):
    c, a = d["coach"], d.get("agent", {})
    last = (c.get("nome") or "Coach").split()[-1]
    needs = [n for n in d["needs"] if n["players"]]
    subject = f"Prospects for {c.get('universidade') or c.get('nome')} · " + ", ".join(n["label"] for n in needs)
    blocks_h = "".join(
        f'<tr><td style="padding:14px 0 4px;font:700 13px Arial,sans-serif;letter-spacing:.06em;text-transform:uppercase;color:#5070f0">{E(n["label"])}</td></tr>'
        + "".join(f'<tr><td style="padding:3px 0;font:14px Arial,sans-serif;color:#0d0d10"><b>{E(j.get("nome"))}</b> &nbsp;<span style="color:#5d6272">{E(line(j))}</span></td></tr>' for j in n["players"])
        for n in needs)
    contact = " · ".join(x for x in [a.get("email"), a.get("phone")] if x)
    html_body = f"""<div style="max-width:620px;font:14px/1.55 Arial,sans-serif;color:#0d0d10">
<img src="cid:att1" alt="Hoopticket College" width="190" style="display:block;margin:0 0 18px">
<p>Coach {E(last)},</p>
<p>Thank you for sharing what you are looking for. Based on your needs, here are the players I would put in front of you:</p>
<table cellpadding="0" cellspacing="0" style="border-collapse:collapse;border-left:4px solid #5070f0;padding-left:12px;margin:6px 0 14px"><tbody>
<tr><td style="padding-left:12px"><table cellpadding="0" cellspacing="0">{blocks_h}</table></td></tr></tbody></table>
<p>The attached PDF has a page per player with photo, measurements, stats, season highlights and full game links, and an eligibility check (academics, English, amateurism, documents).</p>
<p>Happy to set up a call with any of them, or to send transcripts and full game film.</p>
<p>Best regards,<br><b>{E(a.get("name"))}</b><br><span style="color:#5d6272">{E(a.get("role"))}<br>{E(contact)}</span></p>
</div>"""
    text = (f"Coach {last},\n\nThank you for sharing what you are looking for. Based on your needs, here are the players I would put in front of you:\n\n"
            + "\n\n".join(n["label"].upper() + "\n" + "\n".join(f"- {j.get('nome')}: {line(j)}" for j in n["players"]) for n in needs)
            + "\n\nThe attached PDF has a page per player with photo, measurements, stats, season highlights and full game links, and an eligibility check.\n\n"
            + f"Happy to set up a call with any of them, or to send transcripts and full game film.\n\nBest regards,\n{a.get('name')}\n{a.get('role')}\n{contact}")
    return {"subject": subject, "html": html_body, "text": text}

if __name__ == "__main__":
    print(json.dumps(build(json.load(open(sys.argv[1]))), ensure_ascii=False))
