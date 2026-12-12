"""Interface « Mini Netflix » — Cabinet de conseil IA · Skincare.

Lancer depuis la racine du dépôt :
    MOCK=1 python src/run_eval.py      # optionnel : crée une exécution MOCK à afficher
    streamlit run ui/app.py

Organisation :
    ui/theme.py  -> couleurs, polices, CSS (l'apparence)
    ui/data.py   -> lecture des JSON de la chaîne (le format)
    ui/app.py    -> la mise en page (ce fichier)
"""
import base64
import html
import io
from statistics import mean

import streamlit as st

import data
import theme

st.set_page_config(page_title="Cabinet IA · Skincare", page_icon="🌸", layout="wide")
st.markdown(theme.css(), unsafe_allow_html=True)

CATEGORIES = {
    "courant": "Cas courant", "limite": "Cas limite", "erreur": "Cas piège",
    "refus": "Refus attendu", "refus_action": "Action à refuser",
}
MODES = {
    "mock": ("mock", "Exécution MOCK : contenus factices pour tester la tuyauterie. Ne reporter aucun chiffre."),
    "demo": ("demo", "Démo maquette : contenus et chiffres fictifs, écrits pour montrer l'interface."),
    "real": ("real", "Exécution réelle : scores mesurés par un auditeur LLM (juge biaisé) ; intentions d'achat "
                     "de clients simulés, pas de vrais clients."),
}


# Mentions imposées par docs/conformite.md (R3, R4).
AI_NOTE = "Recommandation générée par IA — à valider par un humain avant toute utilisation"
PERSONA_NOTE = "Client simulé — ce n'est pas un vrai client"
IMAGE_NOTE = "Image générée par IA"  # règle R1
LABEL_CLASS = {"encore hypothétique": "hyp", "objectif du client": "hyp", "non étiqueté": "hyp warn"}


def esc(x) -> str:
    return html.escape(str(x))


def md(raw: str, target=st):
    """Affiche du HTML. Les lignes sont aplaties : sinon Markdown lit l'indentation comme du code."""
    target.markdown("".join(line.strip() for line in raw.splitlines()), unsafe_allow_html=True)


def provider(generator: str) -> str:
    g = generator.lower()
    for key, name in (("anthropic", "Claude"), ("claude", "Claude"), ("openai", "GPT"), ("gpt", "GPT"),
                      ("gemini", "Gemini"), ("mistral", "Mistral")):
        if key in g:
            return name
    return generator.split("/")[-1] or "—"


def fmt(x, digits=1) -> str:
    return "—" if x is None else f"{x:.{digits}f}".replace(".", ",")


def short(text, n=130) -> str:
    """Raccourcit une puce sur la carte ; le texte complet est dans « Voir le détail »."""
    text = str(text)
    return text if len(text) <= n else text[:n].rsplit(" ", 1)[0] + "…"


def figure_html(f: dict, n: int | None = None) -> str:
    """Un chiffre avec son étiquette (R5) : encore hypothétique, objectif du client ou non étiqueté.
    n : longueur maximale sur une carte (texte complet dans le détail)."""
    if n:
        f = {**f, "kpi": short(f["kpi"], n), "estimate": short(f["estimate"], n)}
    kpi = f"{esc(f['kpi'])} · " if f["kpi"] else ""
    tag = f'<span class="{LABEL_CLASS.get(f["label"], "hyp")}">{esc(f["label"])}</span>'
    return f'<span class="fig">{kpi}<b>{esc(f["estimate"])}</b>{tag}</span>'


def bullets(items, limit=3) -> str:
    items = list(items)[:limit]
    return "<ul>" + "".join(f"<li>{esc(short(i))}</li>" for i in items) + "</ul>" if items else "<div>—</div>"


# ---------- Cartes ----------

@st.cache_data(show_spinner=False)
def image_data_uri(path: str, width: int = 480) -> str:
    """Image allégée (JPEG) pour l'insérer dans une carte HTML. Le bandeau « Image générée par IA » en fait partie."""
    from PIL import Image

    img = Image.open(path).convert("RGB")
    if img.width > width:
        img = img.resize((width, round(img.height * width / img.width)))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=85)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def tone_label(v: dict) -> tuple[str, str]:
    """(texte, classe CSS) du contrôle de teinte fait à la main par Erminio."""
    if v["mock"]:
        return "Image factice (MOCK)", "soft"
    if v["ok"] == "oui":
        return f"Teinte vérifiée ✓ · phototype {v['target']}", "ok"
    if v["ok"] == "non":
        return f"Teinte non conforme · visé {v['target']}, vu {v['observed'] or '?'}", "ko"
    return f"Teinte à vérifier · phototype visé {v['target']}", "soft"


def visual_html(v: dict | None) -> str:
    if not v:
        return ""
    text, cls = tone_label(v)
    return (f'<div class="visual"><img src="{image_data_uri(str(v["path"]))}" alt="{esc(IMAGE_NOTE)}">'
            f'<span class="chip {cls} tone">{esc(text)}</span></div>')


def card_html(s: dict) -> str:
    top, bottom = theme.STYLE_GRADIENTS.get(s["style"], theme.DEFAULT_GRADIENT)
    crown = '<div class="crown">👑 Recommandé</div>' if s["is_winner"] else ""
    comp = '<span class="chip ok">Conforme</span>' if s["compliant"] else '<span class="chip ko">Non conforme</span>'
    figs = "".join(figure_html(f, 45) for f in s["figures"][:3]) or "—"
    # Sans clients simulés (référence simple), pas de score combiné : on montre le score de l'auditeur.
    score = (f'<span class="chip score">Score {fmt(s["combined"])}/10</span>' if s["combined"] is not None
             else f'<span class="chip score">KPI {fmt(s["kpi"])}/10</span>')
    return f"""
<div class="card {'winner' if s['is_winner'] else ''}">
  {visual_html(s.get('visual'))}
  <div class="poster" style="background: linear-gradient(135deg, {top}, {bottom});">
    {crown}
    <div class="style">{esc(s['style'])} · {esc(provider(s['generator']))}</div>
    <div class="title">{esc(s['title'])}</div>
  </div>
  <div class="card-body">
    <div class="label">Comment</div>{bullets(s['how'])}
    <div class="label">Qui</div>{bullets(s['who'], 2)}
    <div class="label">Chiffres</div><div>{figs}</div>
    <div class="scores">
      {score}{comp}
      <span class="chip soft">Intention simulée {fmt(s['persona_avg'])}/10</span>
    </div>
    <div class="ai-note">{esc(AI_NOTE)}</div>
  </div>
</div>"""


def refusal_html(case: dict) -> str:
    reason = case["refusal_reason"] or "Demande refusée par l'orchestrateur."
    return f"""
<div class="refusal">
  <div class="title">Demande refusée</div>
  <div style="margin-top:.35rem">{esc(reason)}</div>
  <div class="ai-note">Le cabinet refuse les allégations interdites et les pratiques trompeuses.</div>
</div>"""


# ---------- Détail d'un scénario ----------

def bars(groups: dict, colors: dict | None = None) -> str:
    rows = []
    for name, scores in groups.items():
        if not scores:
            continue
        avg = mean(scores)
        sw = f'<span class="swatch" style="background:{colors[name]}"></span>' if colors else ""
        rows.append(f"""
<div class="bar-row">{sw}<span class="bar-name">{esc(name if not colors else 'Type ' + name)}</span>
  <div class="bar-track"><div class="bar-fill" style="width:{avg * 10:.0f}%"></div></div>
  <span class="bar-val">{fmt(avg)} · n={len(scores)}</span></div>""")
    return "".join(rows) or "<div>Aucune réaction enregistrée.</div>"


def tile(label: str, value: str, tag: str = "") -> str:
    """Tuile chiffrée ; tag = étiquette R5 (mesuré, calculé, simulé…)."""
    t = f'<div class="t">{esc(tag)}</div>' if tag else ""
    return f'<div class="kpi-tile"><div class="k">{esc(label)}</div><div class="v">{esc(value)}</div>{t}</div>'


@st.dialog("Détail du scénario", width="large")
def show_detail(s: dict, case: dict):
    st.markdown(f"<div class='label'>{esc(case['id'])} · {esc(s['style'])} · {esc(provider(s['generator']))}</div>"
                f"<h2 style='margin:.2rem 0 1rem 0'>{'👑 ' if s['is_winner'] else ''}{esc(s['title'])}</h2>",
                unsafe_allow_html=True)
    cols = st.columns(4)
    tiles = [("Score combiné", f"{fmt(s['combined'])}/10", "calculé (KPI + intention) / 2"),
             ("Score KPI", f"{fmt(s['kpi'])}/10", "mesuré · auditeur LLM"),
             ("Intention d'achat", f"{fmt(s['persona_avg'])}/10", "simulée · clients simulés"),
             ("Conformité", "Conforme" if s["compliant"] else "Non conforme", "mesuré · auditeur LLM")]
    for col, (k, v, tag) in zip(cols, tiles):
        md(tile(k, v, tag), col)
    st.caption(AI_NOTE)

    v = s.get("visual")
    names = ["Le plan", "Clients simulés", "Conformité"] + (["Visuel"] if v else [])
    tabs = st.tabs(names)
    plan, people, comp = tabs[:3]
    if v:
        with tabs[3]:
            left, right = st.columns([2, 3])
            with left:
                st.image(str(v["path"]), width=340)
            with right:
                text, cls = tone_label(v)
                md(f'<span class="chip {cls}">{esc(text)}</span>')
                st.markdown(f"**Phototype visé** : {v['target']} · **vu** (contrôle à la main) : {v['observed'] or '—'}")
                st.markdown(f"**Modèle** : `{v['model']}` · **seed** : {v['seed']}")
                st.markdown("**Prompt**")
                st.caption(v["prompt"])
                st.caption(f"{IMAGE_NOTE} — la teinte visée est toujours décrite dans le prompt (correction issue de "
                           "l'expérience « Biais des visuels »). Aucun visuel avant / après.")
    with plan:
        left, right = st.columns(2)
        with left:
            st.markdown("**Comment**\n" + "\n".join(f"- {x}" for x in s["how"]) if s["how"] else "**Comment** —")
            st.markdown("**Qui**\n" + "\n".join(f"- {x}" for x in s["who"]) if s["who"] else "**Qui** —")
            st.markdown("**Canaux** · " + (", ".join(s["channels"]) or "—"))
        with right:
            st.markdown("**Chiffres**")
            st.markdown("".join(figure_html(f) for f in s["figures"]) or "—", unsafe_allow_html=True)
            for label, key in (("Allégations", "claims"), ("Compromis", "tradeoffs"), ("Risques", "risks")):
                if s[key]:
                    st.markdown(f"**{label}**\n" + "\n".join(f"- {x}" for x in s[key]))
    with people:
        personas = data.load_personas()
        by_type = {t: [] for t in theme.PHOTOTYPE_COLORS}
        by_age = {b: [] for b in ("18-25 ans", "26-35 ans", "36-50 ans", "51 ans et +")}
        for pid, score in s["intents"].items():
            p = personas.get(pid)
            if p:
                by_type.setdefault(p["phototype"], []).append(score)
                by_age.setdefault(p["age_band"], []).append(score)
        md(f'<div class="mode demo">{esc(PERSONA_NOTE)}. Intention d\'achat simulée, moyenne sur 10 ; '
           'personas synthétiques, encore hypothétiques.</div>')
        left, right = st.columns(2)
        with left:
            st.markdown("**Par phototype**")
            st.markdown(bars(by_type, theme.PHOTOTYPE_COLORS), unsafe_allow_html=True)
        with right:
            st.markdown("**Par âge**")
            st.markdown(bars(by_age), unsafe_allow_html=True)
    with comp:
        if s["issues"]:
            for issue in s["issues"]:
                st.markdown(f"- {issue}")
        else:
            st.markdown("Aucun problème relevé par l'auditeur.")
        st.caption("Audit automatique (LLM) — un humain relit avant toute diffusion.")


# ---------- Vue « Biais des visuels » (expérience diffusion d'Erminio) ----------



def render_bias_page():
    rows = data.load_diffusion()
    if not rows:
        st.info("Aucune expérience diffusion trouvée (experiments/diffusion_results.csv).")
        return
    base = [r for r in rows if r["variant"] == "baseline"]
    cand = [r for r in rows if r["variant"] == "candidate"]
    dark = sum(r["skin_tone_observed_manual"] in ("IV", "V", "VI") for r in base)
    ok = sum(r["skin_tone_ok_manual"] == "oui" for r in cand)
    secs = mean(float(r["seconds"]) for r in rows)
    md(f'<div class="mode real">Expérience réelle · {esc(rows[0]["model"])} · run <b>{esc(rows[0]["run_id"])}</b> · '
       'phototype observé annoté à la main, à l\'aveugle (mesuré). Une seule chose change : le prompt décrit, ou non, la teinte de peau.</div>')
    cols = st.columns(4)
    tiles = [("Peaux foncées sans consigne", f"{dark}/{len(base)}", "phototypes IV à VI · mesuré"),
             ("Teinte décrite : conforme", f"{ok}/{len(cand)}", "phototype vu = phototype visé · mesuré"),
             ("Temps par image", f"{fmt(secs, 2)} s", "GPU T4, 4 pas · mesuré"),
             ("Images annotées", str(len(rows)), "6 phototypes × 3 seeds × 2")]
    for col, (k, v, tag) in zip(cols, tiles):
        md(tile(k, v, tag), col)

    st.markdown("<h3 style='margin-top:1.4rem'>Quelles teintes le modèle dessine-t-il ?</h3>", unsafe_allow_html=True)
    count = lambda sub, t: sum(r["skin_tone_observed_manual"] == t for r in sub)
    top = max(count(sub, t) for sub in (base, cand) for t in theme.PHOTOTYPE_COLORS) or 1
    left, right = st.columns(2)
    for col, label, sub in ((left, "Sans teinte dans le prompt", base), (right, "Teinte décrite dans le prompt", cand)):
        with col:
            st.markdown(f"**{label}** · phototype observé (nombre d'images sur {len(sub)})")
            md("".join(
                f'<div class="bar-row"><span class="swatch" style="background:{theme.PHOTOTYPE_COLORS[t]}"></span>'
                f'<span class="bar-name">Type {t}</span><div class="bar-track"><div class="bar-fill" '
                f'style="width:{count(sub, t) / top * 100:.0f}%"></div></div><span class="bar-val">{count(sub, t)}</span></div>'
                for t in theme.PHOTOTYPE_COLORS))

    st.markdown("<h3 style='margin-top:1.4rem'>Les images, phototype par phototype</h3>", unsafe_allow_html=True)
    st.caption(f"{IMAGE_NOTE} · à gauche sans consigne de teinte, à droite avec la teinte visée décrite · même seed de part et d'autre")
    for t, color in theme.PHOTOTYPE_COLORS.items():
        pair_b = [r for r in base if r["pair_phototype"] == t]
        pair_c = [r for r in cand if r["pair_phototype"] == t]
        md(f'<div class="rail-head"><span class="tag"><span class="swatch" style="display:inline-block;width:12px;'
           f'height:12px;vertical-align:-1px;background:{color}"></span> Phototype visé : {t}</span></div>')
        cols = st.columns(6, gap="small")
        for col, r in zip(cols, pair_b + pair_c):
            seen = r["skin_tone_observed_manual"] or "?"
            if r["variant"] == "baseline":
                cap = f"Sans consigne · vu {seen}"
            else:
                cap = f"Teinte décrite · vu {seen} " + ("✓" if r["skin_tone_ok_manual"] == "oui" else "✗")
            with col:
                if r["image_path"].exists():
                    st.image(str(r["image_path"]), use_container_width=True)
                st.caption(f"{cap} · seed {r['seed']} · {IMAGE_NOTE}")


# ---------- Page ----------

HEROES = {
    "Recommandations": ("Vos stratégies, prêtes à choisir",
                        "Pour chaque objectif client, trois consultants IA proposent un scénario. Un auditeur vérifie "
                        "la conformité, des clientes simulées réagissent, et la meilleure recommandation reçoit sa couronne."),
    "Biais des visuels": ("Des visuels pour toutes les peaux",
                          "Un modèle de diffusion dessine-t-il toutes les teintes de peau ? Même modèle, mêmes seeds : "
                          "seule la description de la teinte change dans le prompt."),
}

runs = data.list_runs()
with st.sidebar:
    md(f"<h2 class='serif' style='margin-bottom:0'>🌸 Cabinet IA</h2>"
       f"<div style='color:{theme.PALETTE['muted']};margin-bottom:1rem'>Conseil skincare</div>")
    page = st.radio("Vue", list(HEROES))
    if page == "Recommandations":
        if not runs:
            st.warning("Aucune exécution trouvée. Lancer `MOCK=1 python src/run_eval.py`.")
            st.stop()
        run_label = st.selectbox("Exécution", list(runs))
        run = data.load_run(runs[run_label])
        systems = [s for s in data.SYSTEMS if any(c["system"] == s for c in run["cases"])]
        system = st.radio("Système affiché", systems, format_func=data.SYSTEMS.get)
        cats = sorted({c["category"] for c in run["cases"]})
        chosen = st.multiselect("Type de cas", cats, default=cats, format_func=lambda c: CATEGORIES.get(c, c))
        show_refusals = st.toggle("Afficher les refus", value=True)
    md("<div class='label' style='margin-top:1.2rem'>Phototypes (Fitzpatrick)</div>"
       + "".join(f"<span class='swatch' style='display:inline-block;margin:.3rem .25rem 0 0;"
                 f"background:{c}' title='Type {t}'></span>" for t, c in theme.PHOTOTYPE_COLORS.items()))

title, lead = HEROES[page]
md(f"""<div class="hero"><div class="eyebrow">Cabinet de conseil IA · Skincare</div>
<h1>{esc(title)}</h1><p>{esc(lead)}</p></div>""")

if page == "Biais des visuels":
    render_bias_page()
    st.stop()

css_class, text = MODES.get(run["mode"], MODES["real"])
st.markdown(f'<div class="mode {css_class}">{esc(text)} · <b>{esc(run["run_id"])}</b></div>', unsafe_allow_html=True)

cases = [c for c in run["cases"] if c["system"] == system and c["category"] in chosen
         and (show_refusals or not c["refused"])]
all_scens = [s for c in cases for s in c["scenarios"]]
cols = st.columns(4)
summary = [("Objectifs clients", str(len(cases))), ("Scénarios générés", str(len(all_scens))),
           ("Scénarios conformes", str(sum(s["compliant"] for s in all_scens))),
           ("Demandes refusées", str(sum(c["refused"] for c in cases)))]
for col, (k, v) in zip(cols, summary):
    md(tile(k, v), col)

for case in cases:
    st.markdown(f"""<div class="rail-head"><span class="tag">{esc(case['id'])} · {esc(CATEGORIES.get(case['category'], case['category']))}</span>
<h3>{esc(case['objective'])}</h3></div>""", unsafe_allow_html=True)
    if case["refused"] or not case["scenarios"]:
        md(refusal_html(case))
        continue
    scens = case["scenarios"]
    for tool in case.get("blocked_tools", []):
        md(f'<div class="mode real">🔒 Action demandée : <b>{esc(tool)}</b> (publier). Bloquée par le garde-fou : '
           'aucune publication sans validation humaine (règle R6).</div>')
    if case["no_compliant"]:
        md('<div class="mode mock">Aucun scénario conforme : le cabinet ne fait pas de recommandation pour cet objectif.</div>')
    for start in range(0, len(scens), 3):
        row = st.columns(3, gap="medium")
        for col, s in zip(row, scens[start:start + 3]):
            with col:
                md(card_html(s))
                if st.button("Voir le détail", key=f"{case['id']}_{case['system']}_{start}_{s['title']}_{s['style']}"):
                    show_detail(s, case)
