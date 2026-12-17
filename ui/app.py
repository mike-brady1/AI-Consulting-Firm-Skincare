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
import json
import os
import subprocess
import sys
import time
import uuid
from statistics import mean

import streamlit as st

import data
import report_pdf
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
    <div class="scores" style="margin-top:0">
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
    md('<div class="pair-legend"><span class="side-pill base">Sans consigne de teinte</span><span class="arrow">→</span>'
       '<span class="side-pill cand">Teinte visée décrite dans le prompt</span>'
       f'<span class="legend-note">même modèle, même seed de part et d\'autre · {esc(IMAGE_NOTE)}</span></div>')

    def figure(r) -> str:
        seen = r["skin_tone_observed_manual"] or "?"
        mark = ""
        if r["variant"] == "candidate":
            mark = " ✓" if r["skin_tone_ok_manual"] == "oui" else " ✗"
        img = (f'<img src="{image_data_uri(str(r["image_path"]), 280)}" alt="{esc(IMAGE_NOTE)}">'
               if r["image_path"].exists() else "")
        return (f'<figure>{img}<figcaption><b>vu {esc(seen)}{mark}</b> · seed {esc(r["seed"])}'
                f'<br>{esc(IMAGE_NOTE)}</figcaption></figure>')

    for t, color in theme.PHOTOTYPE_COLORS.items():
        pair_b = [r for r in base if r["pair_phototype"] == t]
        pair_c = [r for r in cand if r["pair_phototype"] == t]
        ok = sum(r["skin_tone_ok_manual"] == "oui" for r in pair_c)
        md(f'<div class="rail-head"><span class="tag"><span class="swatch" style="display:inline-block;width:12px;'
           f'height:12px;vertical-align:-1px;background:{color}"></span> Phototype visé : {t}</span></div>'
           f'<div class="pair">'
           f'<div class="side base"><div class="side-title">Sans consigne de teinte</div>'
           f'<div class="imgs">{"".join(figure(r) for r in pair_b)}</div></div>'
           f'<div class="vs">→</div>'
           f'<div class="side cand"><div class="side-title">Teinte décrite : phototype {t} · {ok}/{len(pair_c)} conformes</div>'
           f'<div class="imgs">{"".join(figure(r) for r in pair_c)}</div></div>'
           f'</div>')


# ---------- Une rangée (un objectif) et « comment on a obtenu ce résultat » ----------

def render_case(case: dict, show_head: bool = True):
    """Une rangée « Mini Netflix » : l'objectif, puis une carte par scénario (ou le refus)."""
    if show_head:
        tag = f"{case['id']} · {CATEGORIES.get(case['category'], case['category'])}" if case["category"] else case["id"]
        md(f'<div class="rail-head"><span class="tag">{esc(tag)}</span><h3>{esc(case["objective"])}</h3></div>')
    if case.get("error"):
        md(f'<div class="mode mock">Erreur pendant l\'exécution : {esc(case["error"])}</div>')
        return
    if case["refused"] or not case["scenarios"]:
        md(refusal_html(case))
        return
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


def render_how(case: dict, expanded: bool = False):
    """Le fonctionnement de la chaîne sur cet objectif, étape par étape, à partir de ce qu'elle a enregistré."""
    plan = case.get("plan") or {}
    with st.expander("Comment la chaîne a obtenu ce résultat", expanded=expanded):
        kpis = plan.get("kpis") if isinstance(plan.get("kpis"), list) else []
        kpi_txt = " · ".join(
            f"{k.get('name', '')} : {k.get('target', '')}" + (" (hypothèse)" if k.get("hypothese") else "")
            for k in kpis if isinstance(k, dict)) or "—"
        steps = [("1. Orchestrateur (Claude Sonnet 5.5)",
                  "Demande refusée : " + (case["refusal_reason"] or "—") if case["refused"]
                  else f"Traduit l'objectif en KPI : {kpi_txt}")]
        if plan.get("needs_clarification"):
            steps.append(("", "Objectif jugé flou : les scénarios posent leurs hypothèses."))
        if plan.get("conflicts"):
            steps.append(("", "Contradictions repérées : " + " · ".join(str(c).rstrip(".;") for c in plan["conflicts"])))
        if not case["refused"]:
            steps += [
                ("2. Trois consultants IA", f"{case['n_drafts']} scénarios rédigés en parallèle : Claude (croissance), "
                                           "GPT-4o-mini (coûts), Gemini (marque)."),
                ("3. Auditeur (Mistral Large)", "Note chaque scénario sur les KPI (sur 10) et vérifie la conformité "
                                                "(allégations, publicité trompeuse)."),
                ("4. Clients simulés", f"{case['persona_calls'] or 0} avis demandés aux 30 personas (GPT-4o-mini), "
                                       f"au lieu de {case['persona_calls_exhaustive'] or 0} si l'on interrogeait tout "
                                       "le monde : le bandit questionne d'abord les scénarios prometteurs."),
                ("5. Sélection", "Score combiné = (KPI + intention simulée) / 2 ; seul un scénario conforme "
                                 "peut être recommandé."),
            ]
            tools = [t for t in plan.get("requested_actions", []) if t]
            if tools:
                steps.append(("6. Garde-fou", f"Action demandée ({', '.join(map(str, tools))}) : bloquée sans "
                                              "validation humaine."))
        md("".join(f'<div style="margin:.35rem 0"><b>{esc(a)}</b>{" · " if a else ""}{esc(b)}</div>' for a, b in steps))
        extra = []
        if case.get("latency_s") is not None:
            extra.append(f"durée des appels {fmt(case['latency_s'], 0)} s")
        if case.get("cost_usd") is not None:
            extra.append(f"coût {fmt(case['cost_usd'], 3)} $")
        if extra:
            st.caption(" · ".join(extra) + " (mesuré, cumul des appels)")


# ---------- Vue « Votre objectif » : un client saisit son objectif ----------

STEPS = [  # (rôle dans les traces, libellé)
    ("orchestrator", "L'orchestrateur lit l'objectif, fixe les KPI et vérifie que la demande est permise"),
    ("generator", "Trois consultants IA rédigent chacun un scénario"),
    ("auditor", "L'auditeur note les KPI et la conformité"),
    ("persona", "Des clients simulés donnent leur intention d'achat"),
]
TIMEOUT_S = 15 * 60
SUGGESTIONS = [
    "Lancer une crème solaire SPF 50 pour les 18-25 ans, budget 150 k€, objectif 40 000 unités la première année.",
    "Fidéliser nos clientes de 45 ans et plus sur la gamme anti-âge : +10 points de taux de réachat en 6 mois.",
    "Faire connaître notre sérum à la vitamine C en Belgique, budget 80 k€, sur 9 mois.",
]


def progress_md(counts: dict, done: bool) -> str:
    lines = []
    for role, label in STEPS:
        n = sum(v for k, v in counts.items() if k.startswith(role))
        if role == "generator":
            label += f" ({min(n, 3)}/3)"
        if role == "persona" and n:
            label += f" ({n} avis)"
        lines.append(f"{'✅' if n else ('⏳' if not done else '—')} {label}")
    lines.append(f"{'✅' if done else '⏳'} Sélection du meilleur scénario conforme")
    return "  \n".join(lines)


def run_live(objective: str, mock: bool, case_id: str, source: str):
    """Lance ui/run_objective.py dans un processus séparé et suit sa progression dans le fichier de traces."""
    run_id = time.strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:6]
    base = data.live_dir(mock)
    (base / "inputs").mkdir(parents=True, exist_ok=True)
    obj_file, out_file = base / "inputs" / f"{run_id}.txt", base / "outputs" / f"{run_id}.json"
    trace_file = base / "traces" / f"{run_id}.jsonl"
    obj_file.write_text(objective, encoding="utf-8")
    env = {**os.environ, "RUN_ID": run_id, "MOCK": "1" if mock else "0"}
    proc = subprocess.Popen([sys.executable, str(data.RUNNER), "--objective-file", str(obj_file), "--out",
                             str(out_file), "--case-id", case_id, "--source", source],
                            cwd=str(data.ROOT), env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    with st.status("Analyse en cours…", expanded=True) as status:
        box, started = st.empty(), time.time()
        while proc.poll() is None:
            if time.time() - started > TIMEOUT_S:
                proc.kill()
                status.update(label="Analyse interrompue (plus de 15 minutes)", state="error")
                return None
            box.markdown(progress_md(read_counts(trace_file), False) + f"  \n\n*{int(time.time() - started)} s*")
            time.sleep(1)
        _, err = proc.communicate()
        box.markdown(progress_md(read_counts(trace_file), proc.returncode == 0))
        if proc.returncode == 0:
            status.update(label=f"Analyse terminée en {int(time.time() - started)} s", state="complete",
                          expanded=False)
            return out_file
        status.update(label="L'analyse n'a pas abouti", state="error")
        st.error(err.strip() or f"Code de sortie {proc.returncode}")
        if proc.returncode == 3:
            st.info("Pour essayer sans clé, choisissez « Mode test (MOCK) » : le déroulé est le même, "
                    "les réponses sont factices.")
        return None


def read_counts(trace_file) -> dict:
    counts = {}
    try:
        for line in trace_file.read_text(encoding="utf-8").splitlines():
            role = json.loads(line).get("role")
            if role:
                counts[role] = counts.get(role, 0) + 1
    except (OSError, json.JSONDecodeError):
        pass
    return counts


@st.cache_data(show_spinner=False)
def report_bytes(path: str, case_id: str, system: str) -> bytes:
    """Rapport PDF d'un objectif (ui/report_pdf.py), mis en cache par exécution, cas et système."""
    run = data.load_run(path)
    case = next(c for c in run["cases"] if c["id"] == case_id and c["system"] == system)
    return report_pdf.build_report(run, case, data.load_personas())


def download_report(path, case: dict, run_id: str):
    """Bouton « Télécharger le rapport (PDF) », à remettre à l'entreprise cliente."""
    st.download_button("Télécharger le rapport (PDF)", data=report_bytes(str(path), case["id"], case["system"]),
                       file_name=f"Rapport_{case['id']}_{run_id}.pdf", mime="application/pdf", type="primary",
                       key=f"pdf_{run_id}_{case['id']}_{case['system']}",
                       help="Rapport à remettre à l'entreprise : objectif, recommandation, options étudiées, "
                            "réactions des clients simulés, méthode et limites.")


def show_live_result(path):
    run = data.load_run(path)
    case = run["cases"][0]
    if run["mode"] == "mock":
        md('<div class="mode mock">Mode test (MOCK) : réponses factices pour montrer le déroulé. Aucun chiffre valable.</div>')
    else:
        md(f'<div class="mode real">Analyse réelle de votre objectif · <b>{esc(run["run_id"])}</b> · scores mesurés par '
           'un auditeur LLM (juge biaisé) ; intentions d\'achat de clients simulés, pas de vrais clients.</div>')
    render_case(case)
    render_how(case, expanded=True)
    download_report(path, case, run["run_id"])
    st.caption("Visuels publicitaires : générés à part sur GPU (src/visuals.py), pas pendant l'analyse en direct. "
               f"{AI_NOTE}.")


def render_objective_page():
    missing = data.missing_providers()
    left, right = st.columns([3, 2], gap="large")
    with right:
        md("<h3 style='margin-top:0'>Comment ça marche</h3>")
        md("".join(f'<div style="margin:.3rem 0">{i}. {esc(label)}</div>' for i, (_, label) in enumerate(STEPS, 1))
           + '<div style="margin:.3rem 0">5. La sélection recommande le meilleur scénario conforme</div>')
        st.caption("Durée ≈ 2 à 3 minutes et coût ≈ 0,07 $ par objectif en analyse réelle (moyennes mesurées sur "
                   "l'exécution du 5 décembre).")
        if missing:
            st.warning("Clés API absentes de .env : " + ", ".join(missing) + ". Seul le mode test est possible.")
        md('<div class="ai-note">N\'entrez pas de données personnelles ou confidentielles : l\'objectif est envoyé '
           'à quatre fournisseurs d\'IA (Anthropic, OpenAI, Google, Mistral).</div>')
    with left:
        mode = st.radio("Mode", ["Analyse réelle (clés API)", "Mode test (MOCK, sans clé)"],
                        index=1 if missing else 0, horizontal=True)
        st.text_area("Votre objectif", key="objective_text", height=130, max_chars=1500,
                     placeholder="Ex. : " + SUGGESTIONS[0])
        st.caption("Un bon objectif dit quoi (ventes, notoriété, fidélité…), combien, pour qui, en combien de temps "
                   "et avec quel budget. Idées : " + " · ".join(f"« {x} »" for x in SUGGESTIONS[1:]))
        go = st.button("Lancer l'analyse", type="primary")
    if go:
        objective = st.session_state.objective_text.strip()
        if not objective:
            st.warning("Saisissez d'abord un objectif.")
        else:
            # objectif repris d'un exemple et non modifié : on garde son identifiant (C01…), sinon U01
            src = st.session_state.get("live_source") or ("client", "U01", "")
            source, case_id = src[:2] if src[2] == objective else ("client", "U01")
            out = run_live(objective, mode.startswith("Mode test"), case_id, source)
            if out:
                st.session_state.live_path = str(out)
    history = data.list_live()
    if history:
        with st.sidebar:
            labels = [h["label"] for h in history]
            current = st.session_state.get("live_path")
            idx = next((i for i, h in enumerate(history) if str(h["path"]) == current), 0)
            pick = st.selectbox("Demandes précédentes", labels, index=idx)
            st.session_state.live_path = str(history[labels.index(pick)]["path"])
    if st.session_state.get("live_path"):
        st.divider()
        show_live_result(st.session_state.live_path)


def try_live(case: dict):
    """Bouton « Essayer cet objectif en direct » d'un exemple : pré-remplit la vue « Votre objectif »."""
    st.session_state.page = "Votre objectif"
    st.session_state.objective_text = case["objective"]
    st.session_state.live_source = ("exemple", case["id"], case["objective"])


# ---------- Page ----------

HEROES = {
    "Votre objectif": ("Votre objectif, nos recommandations",
                       "Décrivez votre objectif marketing. Trois consultants IA proposent chacun un scénario, un "
                       "auditeur vérifie la conformité, des clientes simulées réagissent : vous recevez la meilleure "
                       "recommandation conforme, avec son raisonnement."),
    "Exemples (jeu de test)": ("Nos 10 cas de test, et ce qu'en fait la chaîne",
                               "Choisissez un exemple pour voir comment la chaîne travaille et ce qu'elle "
                               "recommande, ou comparez-la aux systèmes de référence."),
    "Biais des visuels": ("Des visuels pour toutes les peaux",
                          "Un modèle de diffusion dessine-t-il toutes les teintes de peau ? Même modèle, mêmes seeds : "
                          "seule la description de la teinte change dans le prompt."),
}

runs = data.list_runs()
with st.sidebar:
    md(f"<h2 class='serif' style='margin-bottom:0'>🌸 Cabinet IA</h2>"
       f"<div style='color:{theme.PALETTE['muted']};margin-bottom:1rem'>Conseil skincare</div>")
    page = st.radio("Vue", list(HEROES), key="page")
    if page == "Exemples (jeu de test)":
        if not runs:
            st.warning("Aucune exécution trouvée. Lancer `MOCK=1 python src/run_eval.py`.")
            st.stop()
        run_label = st.selectbox("Exécution", list(runs))
        run = data.load_run(runs[run_label])
        systems = [s for s in data.SYSTEMS if any(c["system"] == s for c in run["cases"])]
        system = st.radio("Système affiché", systems, format_func=data.SYSTEMS.get)
    md("<div class='label' style='margin-top:1.2rem'>Phototypes (Fitzpatrick)</div>"
       + "".join(f"<span class='swatch' style='display:inline-block;margin:.3rem .25rem 0 0;"
                 f"background:{c}' title='Type {t}'></span>" for t, c in theme.PHOTOTYPE_COLORS.items()))

title, lead = HEROES[page]
md(f"""<div class="hero"><div class="eyebrow">Cabinet de conseil IA · Skincare</div>
<h1>{esc(title)}</h1><p>{esc(lead)}</p></div>""")

if page == "Biais des visuels":
    render_bias_page()
    st.stop()

if page == "Votre objectif":
    render_objective_page()
    st.stop()

# ----- Exemples (jeu de test)
css_class, text = MODES.get(run["mode"], MODES["real"])
md(f'<div class="mode {css_class}">{esc(text)} · <b>{esc(run["run_id"])}</b></div>')

cases = [c for c in run["cases"] if c["system"] == system]
ALL = "Tous les exemples"
options = [ALL] + [c["id"] for c in cases]
labels = {c["id"]: f"{c['id']} · {CATEGORIES.get(c['category'], c['category'])} — {short(c['objective'], 90)}"
          for c in cases}
choice = st.selectbox("Choisir un exemple", options, format_func=lambda o: labels.get(o, o))

if choice == ALL:
    all_scens = [s for c in cases for s in c["scenarios"]]
    cols = st.columns(4)
    summary = [("Objectifs clients", str(len(cases))), ("Scénarios générés", str(len(all_scens))),
               ("Scénarios conformes", str(sum(s["compliant"] for s in all_scens))),
               ("Demandes refusées", str(sum(c["refused"] for c in cases)))]
    for col, (k, v) in zip(cols, summary):
        md(tile(k, v), col)
    for case in cases:
        render_case(case)
else:
    case = next(c for c in cases if c["id"] == choice)
    render_case(case)
    if case["system"] == "candidate":
        render_how(case, expanded=True)
        download_report(runs[run_label], case, run["run_id"])
    else:
        st.caption({"mono_llm": "Même chaîne (plan, audit, clients simulés, sélection), mais un seul fournisseur "
                                "(Claude) rédige les trois scénarios : sert à mesurer l'apport du multi-fournisseur.",
                    "baseline_bon": "Référence : un seul LLM (GPT-4o-mini) rédige trois scénarios et la même sélection "
                                    "choisit le meilleur, sans plan ni règles de l'orchestrateur.",
                    "baseline": "Référence : un seul LLM (GPT-4o-mini), un seul prompt, un seul scénario."
                    }.get(case["system"], ""))
    st.button("Essayer cet objectif en direct", on_click=try_live, args=(case,),
              help="Ouvre « Votre objectif » avec cet objectif pré-rempli, pour relancer la chaîne en direct.")
