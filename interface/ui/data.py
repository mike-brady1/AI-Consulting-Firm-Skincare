"""Lecture des exécutions pour l'interface.

C'est le SEUL fichier qui connaît le format des JSON de la chaîne. Quand
`experiments/ui/<run_id>.json` (docs/format_ui.md) existera, il suffira
d'adapter `load_run` ; app.py ne lit que le format normalisé ci-dessous.

Format normalisé :
    run   = {"run_id", "mode": "mock"|"demo"|"real", "note", "cases": [case]}
    case  = {"id", "category", "objective", "system", "refused", "refusal_reason", "scenarios": [scen]}
    scen  = {"title", "how", "who", "figures", "channels", "claims", "tradeoffs", "risks",
             "generator", "style", "kpi", "persona_avg", "combined", "compliant", "issues",
             "intents": {persona_id: note sur 10}, "is_winner"}
"""
import json
import re
from pathlib import Path

# interface/ui/data.py -> parents[2] is the repository root (experiments/, tests/, data/ live there).
ROOT = Path(__file__).resolve().parents[2]
OUTPUTS = ROOT / "experiments" / "outputs"
MOCK_OUTPUTS = ROOT / "experiments" / "mock" / "outputs"  # MOCK=1 runs (git-ignored, never results)
DEMO = Path(__file__).resolve().parent / "demo_run.json"

SYSTEMS = {
    "candidate": "Notre chaîne multi-LLM",
    "mono_llm": "Même chaîne, un seul fournisseur",
    "baseline_bon": "Référence best-of-N",
    "baseline": "Référence simple",
}


def list_runs() -> dict:
    """{libellé affiché: chemin}, exécutions les plus récentes d'abord, démo en dernier."""
    runs = {}
    paths = [*OUTPUTS.glob("*.json"), *MOCK_OUTPUTS.glob("*.json")]
    for path in sorted(paths, key=lambda q: q.name, reverse=True):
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
        m = re.search(r"phototype\s+([IVX]+)", p.get("skin", ""))
        phototype = p.get("phototype") or (m.group(1) if m else "?")
        age = p.get("age", 0)
        band = "18-25 ans" if age <= 25 else "26-35 ans" if age <= 35 else "36-50 ans" if age <= 50 else "51 ans et +"
        out[p["id"]] = {"label": p.get("label", p["id"]), "age": age,
                        "phototype": phototype, "age_band": band}
    return out


def _same(a: dict, b: dict) -> bool:
    return (a.get("generator"), a.get("style"), a.get("scenario", {}).get("title")) == \
           (b.get("generator"), b.get("style"), b.get("scenario", {}).get("title"))


def _scen(raw: dict, is_winner: bool) -> dict:
    s = raw.get("scenario", {}) or {}
    audit = raw.get("audit", {}) or {}
    return {
        "title": s.get("title", "Scénario sans titre"),
        "how": s.get("how", []), "who": s.get("who", []), "figures": s.get("figures", []),
        "channels": s.get("channels", []), "claims": s.get("claims", []),
        "tradeoffs": s.get("tradeoffs", []), "risks": s.get("risks", []),
        "generator": raw.get("generator", ""), "style": raw.get("style", ""),
        "kpi": raw.get("kpi"), "persona_avg": raw.get("persona_avg"), "combined": raw.get("combined"),
        "compliant": bool(raw.get("compliant", audit.get("compliance") == "pass")),
        "issues": audit.get("issues", []),
        "intents": raw.get("intents", {}) or {},
        "is_winner": is_winner,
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
        scens = []
        for raw in out.get("scenarios", []) or []:
            win = bool(best) and _same(raw, best)
            # le gagnant a souvent été testé sur plus de personas : on garde sa version complète
            scens.append(_scen(best if win else raw, win))
        if best and not any(s["is_winner"] for s in scens):
            scens.insert(0, _scen(best, True))
        scens.sort(key=lambda s: (not s["is_winner"], -(s["combined"] or 0)))
        cases.append({
            "id": case_id, "system": system,
            "category": c.get("category", ""), "objective": c.get("objective", case_id),
            "refused": bool(out.get("refused")),
            "refusal_reason": out.get("refusal_reason") or (out.get("plan") or {}).get("refusal_reason", ""),
            "scenarios": scens,
        })
    cases.sort(key=lambda c: c["id"])
    return {"run_id": meta.get("run_id", Path(path).stem), "mode": meta.get("mode", "real"),
            "note": meta.get("note", ""), "cases": cases}
