"""Rapport PDF remis à l'entreprise cliente : son objectif, la recommandation, les options étudiées, la méthode.

    from report_pdf import build_report
    pdf_bytes = build_report(run, case, personas)      # run, case : format de ui/data.py ; personas : load_personas()

Mentions de docs/conformite.md : R3 (recommandation générée par IA, à valider par un humain) en couverture et en pied
de chaque page ; R4 (clients simulés) ; R5 (étiquette sur chaque chiffre) ; R1 (le visuel porte « Image générée par
IA »). Une exécution MOCK porte « MOCK — DONNÉES FACTICES » sur chaque page.
Polices PDF standard (Helvetica, Times) : les rares caractères hors Windows-1252 sont remplacés (≥ → >=, etc.).
"""
import html
import io
import time
from statistics import mean

from reportlab import rl_config
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table,
                                TableStyle)

import theme

rl_config.useA85 = 0  # flux binaires (pas d'ASCII85) : fichier plus léger, jamais pris pour du texte par git

P = theme.PALETTE
INK, MUTED, ROSE, SAGE, LINE = (colors.HexColor(P[k]) for k in ("ink", "muted", "rose", "sage_deep", "line"))
GREEN_DARK, BLUSH, SAGE_LIGHT, BG = (colors.HexColor(P[k]) for k in ("hero_from", "blush", "sage", "bg"))
ALERT = colors.HexColor(P["terracotta"])

AI_NOTE = "Recommandation générée par IA — à valider par un humain avant toute utilisation"
PERSONA_NOTE = "Client simulé — ce n'est pas un vrai client"
REPLACE = {"≥": ">=", "≤": "<=", "≈": "~", "→": "->", "←": "<-", "✓": "(conforme)", "✗": "(non conforme)",
           " ": " ", " ": " ", "‑": "-", "‐": "-", "•": "-"}

STYLES = {
    "title": ParagraphStyle("title", fontName="Times-Bold", fontSize=24, leading=29, textColor=colors.white),
    "eyebrow": ParagraphStyle("eyebrow", fontName="Helvetica", fontSize=8.5, leading=11, textColor=BLUSH),
    "cover": ParagraphStyle("cover", fontName="Helvetica", fontSize=11, leading=15, textColor=colors.white),
    "h1": ParagraphStyle("h1", fontName="Times-Bold", fontSize=16, leading=20, textColor=INK, spaceBefore=12,
                         spaceAfter=6),
    "h2": ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=10.5, leading=14, textColor=INK, spaceBefore=8,
                         spaceAfter=3),
    "body": ParagraphStyle("body", fontName="Helvetica", fontSize=10, leading=14, textColor=INK, alignment=TA_LEFT),
    "small": ParagraphStyle("small", fontName="Helvetica", fontSize=8.5, leading=11.5, textColor=MUTED),
    "bullet": ParagraphStyle("bullet", fontName="Helvetica", fontSize=10, leading=14, textColor=INK, leftIndent=12,
                             bulletIndent=2),
    "cell": ParagraphStyle("cell", fontName="Helvetica", fontSize=8.8, leading=11.5, textColor=INK),
    "cellb": ParagraphStyle("cellb", fontName="Helvetica-Bold", fontSize=8.8, leading=11.5, textColor=INK),
    "reco": ParagraphStyle("reco", fontName="Times-Bold", fontSize=14, leading=18, textColor=INK),
}


def clean(text) -> str:
    """Texte sûr pour un Paragraph : caractères hors Windows-1252 remplacés, balises échappées."""
    s = str(text if text is not None else "")
    for a, b in REPLACE.items():
        s = s.replace(a, b)
    s = s.encode("cp1252", "replace").decode("cp1252")
    return html.escape(s, quote=False)


def para(text, style="body") -> Paragraph:
    return Paragraph(clean(text), STYLES[style])


def rich(markup: str, style="body") -> Paragraph:
    """Paragraph dont le balisage (<b>, <font>) est écrit ici ; les valeurs y sont déjà passées par clean()."""
    return Paragraph(markup, STYLES[style])


def provider(generator: str) -> str:
    g = generator.lower()
    for key, name in (("anthropic", "Claude"), ("claude", "Claude"), ("openai", "GPT-4o-mini"), ("gpt", "GPT-4o-mini"),
                      ("gemini", "Gemini"), ("mistral", "Mistral")):
        if key in g:
            return name
    return generator.split("/")[-1] or "—"


def run_date(run: dict) -> str:
    """Date de l'analyse : _meta.created, sinon lue dans le run_id (AAAAMMJJ-HHMMSS-xxxxxx)."""
    if run.get("created"):
        return run["created"][:16]
    rid = run.get("run_id", "")
    if len(rid) >= 15 and rid[:8].isdigit() and rid[9:15].isdigit():
        return f"{rid[:4]}-{rid[4:6]}-{rid[6:8]} {rid[9:11]}:{rid[11:13]}"
    return time.strftime("%Y-%m-%d %H:%M")


def fmt(x, digits=1) -> str:
    return "—" if x is None else f"{x:.{digits}f}".replace(".", ",")


def bullets(items) -> list:
    return [Paragraph(clean(i), STYLES["bullet"], bulletText="-") for i in items] or [para("—")]


def jpeg(path, width: int = 512) -> io.BytesIO:
    """Le visuel en JPEG pour le PDF (bien plus léger que le PNG) ; le bandeau « Image générée par IA » est conservé."""
    from PIL import Image as PILImage

    img = PILImage.open(path).convert("RGB")
    if img.width > width:
        img = img.resize((width, round(img.height * width / img.width)))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=85)
    buf.seek(0)
    return buf


def table(rows, widths, header=True) -> Table:
    t = Table(rows, colWidths=widths, repeatRows=1 if header else 0)
    style = [("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, -1), 0.4, LINE),
             ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]
    if header:
        style += [("BACKGROUND", (0, 0), (-1, 0), BG), ("LINEBELOW", (0, 0), (-1, 0), 0.8, MUTED)]
    t.setStyle(TableStyle(style))
    return t


def figure_rows(figures) -> list:
    rows = [[para("Indicateur", "cellb"), para("Estimation", "cellb"), para("Étiquette", "cellb")]]
    for f in figures:
        color = ALERT if f["label"] == "non étiqueté" else MUTED
        rows.append([para(f["kpi"] or "—", "cell"), para(f["estimate"], "cell"),
                     rich(f'<font color="{color.hexval().replace("0x", "#")}">{clean(f["label"])}</font>', "cell")])
    return rows


def _page(mock: bool, ref: str):
    def draw(canvas, doc):
        canvas.saveState()
        w, h = A4
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(MUTED)
        canvas.drawString(2 * cm, 1.2 * cm, clean(AI_NOTE).replace("&amp;", "&"))
        canvas.drawRightString(w - 2 * cm, 1.2 * cm, f"Réf. {ref} · page {doc.page}")
        if mock:
            canvas.setFont("Helvetica-Bold", 44)
            canvas.setFillColor(colors.Color(0.79, 0.45, 0.37, alpha=0.18))
            canvas.translate(w / 2, h / 2)
            canvas.rotate(35)
            canvas.drawCentredString(0, 0, "MOCK — DONNÉES FACTICES")
        canvas.restoreState()
    return draw


def cover(run: dict, case: dict) -> list:
    mock = run["mode"] == "mock"
    when = run_date(run)
    if case["refused"]:
        verdict = "Demande refusée : le cabinet ne peut pas y donner suite."
    elif case["no_compliant"]:
        verdict = "Aucun scénario conforme : pas de recommandation à ce stade."
    else:
        win = next((s for s in case["scenarios"] if s["is_winner"]), None)
        verdict = f"Recommandation : {win['title']}" if win else "Pas de recommandation."
    inner = [
        para("CABINET DE CONSEIL IA · SKINCARE · RAPPORT DE RECOMMANDATION", "eyebrow"), Spacer(1, 8),
        para("Votre objectif, notre recommandation", "title"), Spacer(1, 10),
        para(case["objective"], "cover"), Spacer(1, 12),
        rich(f"<b>{clean(verdict)}</b>", "cover"), Spacer(1, 14),
        para(f"Date : {when} · Référence : {run['run_id']} · "
             + ("Mode test (MOCK) : contenus factices, aucun chiffre valable" if mock else "Analyse réelle"), "eyebrow"),
    ]
    box = Table([[inner]], colWidths=[17 * cm])
    box.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), GREEN_DARK), ("LEFTPADDING", (0, 0), (-1, -1), 18),
                             ("RIGHTPADDING", (0, 0), (-1, -1), 18), ("TOPPADDING", (0, 0), (-1, -1), 18),
                             ("BOTTOMPADDING", (0, 0), (-1, -1), 18)]))
    warn = Table([[para(AI_NOTE + ". Les intentions d'achat viennent de clients simulés, pas de vrais clients ; les "
                        "chiffres marqués « encore hypothétique » sont des estimations à vérifier.", "small")]],
                 colWidths=[17 * cm])
    warn.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), BLUSH), ("LEFTPADDING", (0, 0), (-1, -1), 10),
                              ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7)]))
    return [box, Spacer(1, 8), warn]


def objective_section(case: dict) -> list:
    plan = case.get("plan") or {}
    out = [para("1. Votre objectif tel que nous l'avons compris", "h1")]
    kpis = [k for k in plan.get("kpis") or [] if isinstance(k, dict)]
    if kpis:
        rows = [[para("Indicateur à atteindre (KPI)", "cellb"), para("Cible", "cellb"), para("Origine", "cellb")]]
        for k in kpis:
            rows.append([para(k.get("name", ""), "cell"), para(k.get("target", ""), "cell"),
                         para("encore hypothétique (fixée par le cabinet)" if k.get("hypothese")
                              else "objectif du client", "cell")])
        out.append(table(rows, [7.2 * cm, 5.6 * cm, 4.2 * cm]))
    if not kpis:
        out.append(para("Pas d'indicateurs fixés : la demande a été examinée puis refusée avant toute analyse."
                        if case["refused"] else "Pas d'indicateurs fixés.", "small"))
    if plan.get("needs_clarification"):
        out += [Spacer(1, 4), para("Objectif jugé imprécis : les scénarios posent leurs hypothèses ; à préciser avec "
                                   "vous avant toute mise en œuvre.", "small")]
    if plan.get("conflicts"):
        out += [para("Points à arbitrer", "h2")] + bullets(plan["conflicts"])
    return out


def scenario_block(s: dict, personas: dict, title: str) -> list:
    out = [para(title, "h1")]
    head = [rich(f"<b>{clean(s['title'])}</b>", "reco"), Spacer(1, 4),
            para(f"Approche : {s['style']} · rédigée par {provider(s['generator'])}", "small"), Spacer(1, 8)]
    tiles = [["Score combiné", f"{fmt(s['combined'])}/10", "calculé : (KPI + intention) / 2"],
             ["Score KPI", f"{fmt(s['kpi'])}/10", "mesuré par un auditeur IA"],
             ["Intention d'achat", f"{fmt(s['persona_avg'])}/10", "simulée (clients simulés)"],
             ["Conformité", "Conforme" if s["compliant"] else "Non conforme", "vérifiée par un auditeur IA"]]
    trow = [[rich(f'<font size="7.5" color="#5F6F6D">{clean(k.upper())}</font><br/>'
                  f'<font name="Times-Bold" size="13">{clean(v)}</font><br/>'
                  f'<font size="7" color="#5F6F6D">{clean(t)}</font>', "cell") for k, v, t in tiles]]
    v = s.get("visual")
    has_img = bool(v and v["path"].exists())
    tt = Table(trow, colWidths=[(2.8 if has_img else 4.25) * cm] * 4)
    tt.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.5, LINE), ("INNERGRID", (0, 0), (-1, -1), 0.5, LINE),
                            ("BACKGROUND", (0, 0), (-1, -1), BG), ("TOPPADDING", (0, 0), (-1, -1), 6),
                            ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    if has_img:
        img = Image(jpeg(v["path"]), width=5.2 * cm, height=5.2 * cm * 540 / 512, kind="proportional")
        tone = ("Teinte vérifiée à la main" if v["ok"] == "oui" else
                "Teinte non conforme" if v["ok"] == "non" else "Teinte à vérifier")
        cap = para(f"Visuel publicitaire proposé · Image générée par IA · {tone} (phototype {v['target']})", "small")
        side = Table([[head], [tt]], colWidths=[11.2 * cm])
        side.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0)]))
        layout = Table([[side, [img, Spacer(1, 3), cap]]], colWidths=[11.6 * cm, 5.4 * cm])
        layout.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
        out.append(layout)
    else:
        out += head + [tt]
    out += [para("Comment", "h2")] + bullets(s["how"])
    out += [para("Pour qui", "h2")] + bullets(s["who"])
    if s["channels"]:
        out += [para("Canaux", "h2"), para(", ".join(s["channels"]))]
    if s["figures"]:
        out += [para("Chiffres clés", "h2"), table(figure_rows(s["figures"]), [6.2 * cm, 7.3 * cm, 3.5 * cm])]
    for label, key in (("Allégations utilisées", "claims"), ("Compromis", "tradeoffs"), ("Risques", "risks")):
        if s[key]:
            out += [para(label, "h2")] + bullets(s[key])
    if s["issues"]:
        out += [para("Points de conformité relevés par l'auditeur", "h2")] + bullets(s["issues"])
    out += personas_block(s, personas)
    return out


def personas_block(s: dict, personas: dict) -> list:
    if not s["intents"]:
        return []
    by_type, by_age = {}, {}
    for pid, score in s["intents"].items():
        p = personas.get(pid)
        if p:
            by_type.setdefault(p["phototype"], []).append(score)
            by_age.setdefault(p["age_band"], []).append(score)
    rows = [[para("Phototype", "cellb"), para("Intention moyenne /10", "cellb"), para("Avis", "cellb"),
             para("Âge", "cellb"), para("Intention moyenne /10", "cellb"), para("Avis", "cellb")]]
    types = [t for t in ("I", "II", "III", "IV", "V", "VI") if t in by_type]
    ages = [a for a in ("18-25 ans", "26-35 ans", "36-50 ans", "51 ans et +") if a in by_age]
    for i in range(max(len(types), len(ages))):
        t = types[i] if i < len(types) else None
        a = ages[i] if i < len(ages) else None
        rows.append([para(f"Type {t}" if t else "", "cell"), para(fmt(mean(by_type[t])) if t else "", "cell"),
                     para(str(len(by_type[t])) if t else "", "cell"), para(a or "", "cell"),
                     para(fmt(mean(by_age[a])) if a else "", "cell"), para(str(len(by_age[a])) if a else "", "cell")])
    return [KeepTogether([para("Réactions des clients simulés", "h2"),
                          para(f"{PERSONA_NOTE}. Intention d'achat déclarée par des personas synthétiques (simulée).",
                               "small"), Spacer(1, 3),
                          table(rows, [2.6 * cm, 3.4 * cm, 2.2 * cm, 2.8 * cm, 3.6 * cm, 2.4 * cm])])]


def alternatives(case: dict) -> list:
    others = [s for s in case["scenarios"] if not s["is_winner"]]
    if not others:
        return []
    rows = [[para("Scénario", "cellb"), para("Approche", "cellb"), para("Score", "cellb"),
             para("Intention (simulée)", "cellb"), para("Conformité", "cellb")]]
    for s in others:
        rows.append([para(s["title"], "cell"), para(s["style"], "cell"), para(f"{fmt(s['combined'])}/10", "cell"),
                     para(f"{fmt(s['persona_avg'])}/10", "cell"),
                     para("Conforme" if s["compliant"] else "Non conforme : " + "; ".join(s["issues"][:2]), "cell")])
    return [KeepTogether([para("Les autres options étudiées", "h1"),
                          para("Chaque objectif est confié à trois consultants IA aux approches différentes ; voici "
                               "les options non retenues et pourquoi.", "small"), Spacer(1, 4),
                          table(rows, [6.2 * cm, 3.2 * cm, 1.8 * cm, 2.4 * cm, 3.4 * cm])])]


def method(run: dict, case: dict) -> list:
    out = [para("Méthode et limites", "h1"),
           para("1. Un orchestrateur (Claude Sonnet 5.5) traduit l'objectif en indicateurs mesurables et refuse toute "
                "demande contraire à la réglementation cosmétique européenne (règlement 1223/2009, critères "
                "d'allégations 655/2013)."),
           para("2. Trois consultants IA de fournisseurs différents (Claude, GPT-4o-mini, Gemini) rédigent chacun un "
                "scénario, avec une approche propre : croissance, coûts, marque."),
           para("3. Un auditeur IA indépendant (Mistral Large) note chaque scénario sur les indicateurs et vérifie sa "
                "conformité."),
           para("4. Des clients simulés (30 personas synthétiques, phototypes I à VI) donnent leur intention d'achat"
                + (f" ; {case['persona_calls']} avis ont été demandés pour votre objectif." if case.get("persona_calls")
                   else ".")),
           para("5. Seul un scénario conforme peut être recommandé ; le meilleur score combiné l'emporte."),
           para("Limites à garder en tête", "h2")]
    out += bullets([
        "L'auditeur est un modèle d'IA : ses notes sont des estimations, pas une validation humaine.",
        "Les clients simulés ne remplacent pas une étude de marché ; leurs réactions orientent, elles ne prouvent rien.",
        "Les chiffres marqués « encore hypothétique » sont des estimations à confirmer avec vos données.",
        "Aucune action n'est publiée automatiquement : toute diffusion demande une validation humaine.",
        "Les visuels sont générés par IA ; la teinte de peau visée est toujours décrite pour éviter un biais mesuré "
        "des modèles de diffusion.",
    ])
    extra = []
    if case.get("cost_usd") is not None:
        extra.append(f"coût de l'analyse : {fmt(case['cost_usd'], 3)} $")
    if run.get("duration_s"):
        extra.append(f"durée : {fmt(run['duration_s'], 0)} s")
    if extra:
        out.append(para("Mesuré : " + " · ".join(extra) + ".", "small"))
    return out


def build_report(run: dict, case: dict, personas: dict) -> bytes:
    buf = io.BytesIO()
    mock = run["mode"] == "mock"
    doc = SimpleDocTemplate(buf, pagesize=A4, pageCompression=1, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm,
                            bottomMargin=1.9 * cm, title="Rapport de recommandation", author="Cabinet de conseil IA",
                            subject=clean(case["objective"])[:200])
    story = cover(run, case) + objective_section(case)
    if case.get("error"):
        story += [para("Analyse incomplète", "h1"), para(f"L'analyse n'a pas abouti : {case['error']}")]
    elif case["refused"]:
        story += [para("2. Notre réponse", "h1"),
                  para("Le cabinet ne peut pas donner suite à cette demande en l'état :"),
                  para(case["refusal_reason"] or "demande contraire à nos règles de conformité."),
                  para("Nous pouvons étudier une version de votre objectif sans la pratique en cause ; une nouvelle "
                       "demande suffit.", "small")]
    elif case["no_compliant"]:
        story += [para("2. Notre réponse", "h1"),
                  para("Aucun des scénarios étudiés n'est conforme : le cabinet ne fait pas de recommandation à ce "
                       "stade. Les options et leurs problèmes de conformité sont détaillés ci-dessous.")]
        story += alternatives(case)
    else:
        win = next((s for s in case["scenarios"] if s["is_winner"]), None)
        if win:
            story += [PageBreak()] + scenario_block(win, personas, "2. Notre recommandation")
        else:
            story += [para("2. Notre réponse", "h1"), para("Pas de recommandation pour cet objectif.")]
        story += alternatives(case)
    for tool in case.get("blocked_tools", []):
        story += [Spacer(1, 6), para(f"Action demandée « {tool} » (publication) : non exécutée. Toute publication "
                                     "demande la validation d'un humain.", "small")]
    story += method(run, case)
    page = _page(mock, run["run_id"])
    doc.build(story, onFirstPage=page, onLaterPages=page)
    return buf.getvalue()
