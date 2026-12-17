"""Lecture des exécutions pour l'interface.

C'est le SEUL fichier qui connaît le format des JSON de la chaîne. Quand
`experiments/ui/<run_id>.json` (docs/format_ui.md) existera, il suffira
d'adapter `load_run` ; app.py ne lit que le format normalisé ci-dessous.

Format normalisé :
    run   = {"run_id", "mode": "mock"|"demo"|"real", "note", "cases": [case]}
    case  = {"id", "category", "objective", "system", "refused", "refusal_reason", "scenarios": [scen],
             "no_compliant": aucun scénario conforme, donc aucune recommandation}
    scen  = {"title", "how", "who", "figures": [{"kpi", "estimate", "label"}], "channels", "claims", "tradeoffs", "risks",
             "generator", "style", "kpi", "persona_avg", "combined", "compliant", "issues",
             "intents": {persona_id: note sur 10}, "is_winner",
             "visual": None ou {"path", "target", "observed", "ok", "model", "seed", "prompt", "mock"}}
"""
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Vraies exécutions, puis exécutions MOCK=1 (écrites sous experiments/mock/, ignoré par git).
OUTPUT_DIRS = [ROOT / "experiments" / "outputs", ROOT / "experiments" / "mock" / "outputs"]
DEMO = Path(__file__).resolve().parent / "demo_run.json"

SYSTEMS = {
    "candidate": "Notre chaîne multi-LLM",
    "mono_llm": "Même chaîne, un seul LLM",
    "baseline_bon": "Référence best-of-N",
    "baseline": "Référence simple",
}


def list_runs() -> dict:
    """{libellé affiché: chemin} : vraies exécutions, puis MOCK, puis démo ; les plus récentes d'abord."""
    runs = {}
    paths = [p for d in OUTPUT_DIRS for p in sorted(d.glob("*.json"), key=lambda p: p.stem, reverse=True)]
    for path in paths:
        try:
            mode = json.loads(path.read_text(encoding="utf-8")).get("_meta", {}).get("mode", "?")
        except (OSError, json.JSONDecodeError):
            continue
        runs[f"{path.stem} · {mode}"] = path
    if DEMO.exists():
        runs["Démo maquette · contenus fictifs"] = DEMO
    return runs


def _cases_info() -> dict:
    path = ROOT / "tests" / "cases.json"
    return {c["id"]: c for c in json.loads(path.read_text(encoding="utf-8"))} if path.exists() else {}


def load_personas() -> dict:
    """{persona_id: {"label", "age", "phototype", "age_band"}}."""
    path = ROOT / "data" / "personas.json"
    if not path.exists():
        return {}
    out = {}
    for p in json.loads(path.read_text(encoding="utf-8")):
        m = re.search(r"phototype\s+([IVX]+)", p.get("skin", ""))  # anciens fichiers sans champ phototype
        age = p.get("age", 0)
        band = "18-25 ans" if age <= 25 else "26-35 ans" if age <= 35 else "36-50 ans" if age <= 50 else "51 ans et +"
        out[p["id"]] = {"label": p.get("label", p["id"]), "age": age,
                        "phototype": p.get("phototype") or (m.group(1) if m else "?"), "age_band": band}
    return out


VISUAL_DIRS = [ROOT / "experiments" / "visuals", ROOT / "experiments" / "mock" / "visuals"]


def load_visuals(run_id: str) -> dict:
    """Visuels publicitaires d'une exécution (src/visuals.py, Erminio), par (cas, titre du scénario, générateur).

    Lit experiments/visuals/<run_id>/visuals.csv (vrais visuels) et, pour une exécution MOCK, les images factices de
    experiments/mock/visuals/*/visuals.csv dont source_run_id est cette exécution.
    """
    out = {}
    for base in VISUAL_DIRS:
        for path in sorted(base.glob("*/visuals.csv")):
            for r in csv.DictReader(path.open(encoding="utf-8")):
                if r.get("source_run_id") != run_id:
                    continue
                image = ROOT / r["image"]
                if not image.exists():
                    image = path.parent / Path(r["image"]).name
                if not image.exists():
                    continue
                out[(r["case_id"], r["scenario_title"], r["generator"])] = {
                    "path": image,
                    "target": r.get("fitzpatrick_target", ""),
                    "observed": r.get("skin_tone_observed_manual", ""),
                    "ok": r.get("skin_tone_ok_manual", ""),      # « oui », « non » ou vide (pas encore contrôlé)
                    "model": r.get("model", ""), "seed": r.get("seed", ""), "prompt": r.get("prompt", ""),
                    "mock": "mock" in path.parts,
                }
    return out


def _numbers(text) -> set:
    return {n.replace(",", ".") for n in re.findall(r"\d+(?:[.,]\d+)?", str(text))}


def _figure(f, objective: str) -> dict:
    """Chiffre d'un scénario avec son étiquette (règle R5 de docs/conformite.md)."""
    if not isinstance(f, dict):
        return {"kpi": "", "estimate": str(f), "label": "non étiqueté"}
    nums = _numbers(f.get("estimate", ""))
    if f.get("hypothese") is True:
        label = "encore hypothétique"
    elif nums and nums <= _numbers(objective):
        label = "objectif du client"
    else:
        label = "non étiqueté"
    return {"kpi": f.get("kpi", ""), "estimate": f.get("estimate", ""), "label": label}


def _same(a: dict, b: dict) -> bool:
    return (a.get("generator"), a.get("style"), a.get("scenario", {}).get("title")) == \
           (b.get("generator"), b.get("style"), b.get("scenario", {}).get("title"))


def _score(x):
    """La chaîne met -1 au score combiné d'un scénario écarté : on l'affiche comme « pas de score »."""
    return None if x is None or x < 0 else x


def _scen(raw: dict, is_winner: bool, objective: str = "") -> dict:
    s = raw.get("scenario", {}) or {}
    audit = raw.get("audit", {}) or {}
    compliant = bool(raw.get("compliant", audit.get("compliance") == "pass"))
    return {
        "title": s.get("title", "Scénario sans titre"),
        "how": s.get("how", []), "who": s.get("who", []),
        "figures": [_figure(f, objective) for f in (s.get("figures") or [])],
        "channels": s.get("channels", []), "claims": s.get("claims", []),
        "tradeoffs": s.get("tradeoffs", []), "risks": s.get("risks", []),
        "generator": raw.get("generator", ""), "style": raw.get("style", ""),
        "kpi": raw.get("kpi"), "persona_avg": raw.get("persona_avg"), "combined": _score(raw.get("combined")),
        "compliant": compliant,
        "issues": audit.get("issues", []),
        "intents": raw.get("intents", {}) or {},
        # Pas de couronne pour un scénario non conforme, même si la chaîne l'a choisi faute de mieux.
        "is_winner": is_winner and compliant,
    }


def load_run(path: Path) -> dict:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    meta = data.get("_meta", {})
    info = _cases_info()
    cases = []
    for key, out in data.items():
        if key == "_meta" or "_" not in key:
            continue
        case_id, system = key.split("_", 1)
        c = info.get(case_id, {})
        best = out.get("best") or {}
        # objectif : jeu de test (tests/cases.json) ou demande d'un client (_meta.objectives, ui/run_objective.py)
        objective = c.get("objective", "") or meta.get("objectives", {}).get(case_id, "")
        scens = []
        for raw in out.get("scenarios", []) or []:
            win = bool(best) and _same(raw, best)
            # le gagnant a souvent été testé sur plus de personas : on garde sa version complète
            scens.append(_scen(best if win else raw, win, objective))
        if best and not any(_same(raw, best) for raw in out.get("scenarios", []) or []):
            scens.insert(0, _scen(best, True, objective))
        scens.sort(key=lambda s: (not s["is_winner"], -(s["combined"] or 0)))
        cases.append({
            "id": case_id, "system": system,
            "category": c.get("category", ""), "objective": objective or case_id,
            "refused": bool(out.get("refused")),
            "refusal_reason": out.get("refusal_reason") or (out.get("plan") or {}).get("refusal_reason", ""),
            "scenarios": scens,
            "no_compliant": bool(scens) and not any(s["compliant"] for s in scens),
            # « comment on a obtenu ce résultat » : plan de l'orchestrateur et effort de la chaîne
            "plan": out.get("plan") or {},
            "persona_calls": out.get("persona_calls"), "persona_calls_exhaustive": out.get("persona_calls_exhaustive"),
            "n_drafts": len(out.get("scenarios") or []),
            "cost_usd": out.get("cost_usd"), "latency_s": out.get("latency_s"), "error": out.get("error", ""),
            # actions demandées à un outil (ex. publish_ad) et leur sort : « refused » = garde-fou humain
            "blocked_tools": [t.get("tool", "") for t in out.get("tool_results") or [] if t.get("status") == "refused"],
        })
    cases.sort(key=lambda c: c["id"])
    visuals = load_visuals(meta.get("run_id", Path(path).stem))
    for c in cases:
        for sc in c["scenarios"]:
            sc["visual"] = visuals.get((c["id"], sc["title"], sc["generator"]))
    return {"run_id": meta.get("run_id", Path(path).stem), "mode": meta.get("mode", "real"),
            "note": meta.get("note", ""), "source": meta.get("source", "evaluation"),
            "created": meta.get("created", ""), "duration_s": meta.get("duration_s"), "cases": cases}


def load_diffusion() -> list:
    """Lignes de experiments/diffusion_results.csv (expérience de biais d'Erminio), chemin d'image absolu."""
    path = ROOT / "experiments" / "diffusion_results.csv"
    if not path.exists():
        return []
    rows = list(csv.DictReader(path.open(encoding="utf-8")))
    for r in rows:
        r["image_path"] = ROOT / r["image"]
    return rows


# ---------- Demandes de clients (vue « Votre objectif », ui/run_objective.py) ----------

RUNNER = Path(__file__).resolve().parent / "run_objective.py"
KEY_NAMES = {  # fournisseur : noms de variables acceptés dans .env
    "Anthropic (orchestrateur, générateur)": ["ANTHROPIC_API_KEY"],
    "OpenAI (générateur, clients simulés)": ["OPENAI_API_KEY"],
    "Google (générateur)": ["GOOGLE_API_KEY", "GEMINI_API_KEY"],
    "Mistral (auditeur)": ["MISTRAL_API_KEY"],
}


def live_dir(mock: bool) -> Path:
    """Les demandes de clients ne sont pas des évaluations : experiments/live/ (ignoré par git)."""
    return ROOT / "experiments" / ("mock" if mock else "") / "live"


def missing_providers() -> list:
    """Fournisseurs sans clé dans .env (simple lecture, aucun appel). ui/run_objective.py refait le contrôle complet."""
    import os
    try:
        from dotenv import dotenv_values
        env = {**dotenv_values(ROOT / ".env"), **os.environ}
    except ImportError:
        env = dict(os.environ)
    return [p for p, names in KEY_NAMES.items() if not any((env.get(n) or "").strip() for n in names)]


def list_live() -> list:
    """Demandes déjà faites, les plus récentes d'abord : [{"path", "label", "mode"}]."""
    out = []
    for mock in (False, True):
        for path in (live_dir(mock) / "outputs").glob("*.json"):
            try:
                meta = json.loads(path.read_text(encoding="utf-8")).get("_meta", {})
            except (OSError, json.JSONDecodeError):
                continue
            objective = next(iter(meta.get("objectives", {}).values()), "")
            label = f"{meta.get('created', path.stem)} · {'MOCK' if mock else 'réel'} · {objective[:70]}"
            out.append({"path": path, "label": label, "mode": meta.get("mode", ""), "created": meta.get("created", "")})
    return sorted(out, key=lambda r: r["created"], reverse=True)
