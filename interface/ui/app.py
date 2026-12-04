"""Interface « Mini Netflix » — Cabinet de conseil IA · Skincare.

Lancer depuis la racine du dépôt :
    MOCK=1 python src/run_eval.py      # optionnel : crée une exécution MOCK à afficher
    streamlit run ui/app.py

Organisation :
    ui/theme.py  -> couleurs, polices, CSS (l'apparence)
    ui/data.py   -> lecture des JSON de la chaîne (le format)
    ui/app.py    -> la mise en page (ce fichier)
"""
import html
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
    "real": ("real", "Exécution réelle : scores mesurés. Intentions d'achat issues de clients simulés."),
}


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


def figure_html(f) -> str:
    if isinstance(f, dict):
        hyp = '<span class="hyp">hypothèse</span>' if f.get("hypothese") else ""
        return f'<span class="fig">{esc(f.get("kpi", ""))} · <b>{esc(f.get("estimate", ""))}</b>{hyp}</span>'
    return f'<span class="fig">{esc(f)}</span>'


def bullets(items, limit=3) -> str:
    items = list(items)[:limit]
    return "<ul>" + "".join(f"<li>{esc(i)}</li>" for i in items) + "</ul>" if items else "<div>—</div>"


# ---------- Cartes ----------

def card_html(s: dict) -> str:
    top, bottom = theme.STYLE_GRADIENTS.get(s["style"], theme.DEFAULT_GRADIENT)
    crown = '<div class="crown">👑 Recommandé</div>' if s["is_winner"] else ""
    comp = '<span class="chip ok">Conforme</span>' if s["compliant"] else '<span class="chip ko">Non conforme</span>'
    figs = "".join(figure_html(f) for f in s["figures"][:3]) or "—"
    return f"""
<div class="card {'winner' if s['is_winner'] else ''}">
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
      <span class="chip score">Score {fmt(s['combined'])}/10</span>{comp}
      <span class="chip soft">Intention {fmt(s['persona_avg'])}/10</span>
    </div>
    <div class="ai-note">Scénario généré par IA · à valider par un humain</div>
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


def tile(label: str, value: str) -> str:
    return f'<div class="kpi-tile"><div class="k">{esc(label)}</div><div class="v">{esc(value)}</div></div>'


@st.dialog("Détail du scénario", width="large")
def show_detail(s: dict, case: dict):
    st.markdown(f"<div class='label'>{esc(case['id'])} · {esc(s['style'])} · {esc(provider(s['generator']))}</div>"
                f"<h2 style='margin:.2rem 0 1rem 0'>{'👑 ' if s['is_winner'] else ''}{esc(s['title'])}</h2>",
                unsafe_allow_html=True)
    cols = st.columns(4)
    tiles = [("Score combiné", f"{fmt(s['combined'])}/10"), ("Score KPI (auditeur)", f"{fmt(s['kpi'])}/10"),
             ("Intention d'achat", f"{fmt(s['persona_avg'])}/10"),
             ("Conformité", "Conforme" if s["compliant"] else "Non conforme")]
    for col, (k, v) in zip(cols, tiles):
        md(tile(k, v), col)

    plan, people, comp = st.tabs(["Le plan", "Clients simulés", "Conformité"])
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
        st.caption("Intention d'achat moyenne sur 10 · clients simulés (personas synthétiques, encore hypothétiques)")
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


# ---------- Page ----------

runs = data.list_runs()
with st.sidebar:
    st.markdown("<h2 class='serif' style='margin-bottom:0'>🌸 Cabinet IA</h2>"
                "<div style='color:#8A7B74;margin-bottom:1rem'>Conseil skincare</div>", unsafe_allow_html=True)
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
    st.markdown("<div class='label' style='margin-top:1.2rem'>Phototypes (Fitzpatrick)</div>"
                + "".join(f"<span class='swatch' style='display:inline-block;margin:.3rem .25rem 0 0;"
                          f"background:{c}' title='Type {t}'></span>" for t, c in theme.PHOTOTYPE_COLORS.items()),
                unsafe_allow_html=True)

st.markdown("""
<div class="hero">
  <div class="eyebrow">Cabinet de conseil IA · Skincare</div>
  <h1>Vos stratégies, prêtes à choisir</h1>
  <p>Pour chaque objectif client, trois consultants IA proposent un scénario. Un auditeur vérifie la conformité,
  des clientes simulées réagissent, et la meilleure recommandation reçoit sa couronne.</p>
</div>""", unsafe_allow_html=True)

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
    for start in range(0, len(scens), 3):
        row = st.columns(3, gap="medium")
        for col, s in zip(row, scens[start:start + 3]):
            with col:
                md(card_html(s))
                if st.button("Voir le détail", key=f"{case['id']}_{case['system']}_{start}_{s['title']}_{s['style']}"):
                    show_detail(s, case)
