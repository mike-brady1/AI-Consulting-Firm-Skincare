"""Vision personas: does seeing the ad visual change a persona's purchase intent?

Paired experiment on the visuals of a run (src/visuals.py, experiments/visuals/<run_id>/visuals.csv). For each
visual and each persona, the persona model rates the same scenario twice, with the same model, temperature and seed:
  text    = prompts.PERSONA, the scenario as JSON (what the pipeline does);
  vision  = prompts.PERSONA_VISION (one more line: an ad visual is attached), the same JSON + the image.
What changes is the image and the line that announces it. The paired difference vision - text, persona by persona,
is the measure; it is also split by the gap between the persona's phototype and the phototype of the visual.

Persona reactions are simulations, not market evidence: report them as such.

Outputs (experiments/vision_personas/<source_run_id>/):
    <run_id>.csv            one row per (visual, persona): both intents, reasons, cost
    <run_id>_summary.json   means, paired difference with a 95% bootstrap interval, by case and by phototype gap
MOCK=1 reads the MOCK run and its MOCK visuals and writes under experiments/mock/ (never results).

Usage:
    python src/vision_personas.py --dry-run                 # latest run with visuals: planned calls, no API call
    python src/vision_personas.py --run 20261205-002827-cb1bf1          # 8 visuals x 30 personas x 2 = 480 calls
    python src/vision_personas.py --personas 10             # first 10 personas of the seeded order only
"""
import argparse
import csv
import json
import random
import statistics as st
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import prompts as P  # noqa: E402
from llm import EXP_DIR, MOCK, SEED, TEMPERATURE, call, missing_keys, run_id  # noqa: E402
from pipeline import PERSONA_MODEL, PERSONAS, _intent, persona_order  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUTPUTS = EXP_DIR / "outputs"
VISUALS = EXP_DIR / "visuals"
OUT = EXP_DIR / "vision_personas"
PT = ["I", "II", "III", "IV", "V", "VI"]
FIELDS = ["run_id", "source_run_id", "case_id", "n", "image", "visual_phototype", "persona_id", "persona_phototype",
          "phototype_gap", "model", "temperature", "seed", "prompt_version", "intent_text", "intent_vision", "diff",
          "reason_text", "reason_vision", "cost_usd"]


def latest_run_with_visuals() -> str:
    runs = sorted(p.parent.name for p in VISUALS.glob("*/visuals.csv"))
    if not runs:
        sys.exit(f"No visuals in {VISUALS}: run src/visuals.py first (and add its visuals.csv), or pass --run.")
    return runs[-1]


def scenario_for(outputs: dict, row: dict) -> dict | None:
    """The scenario a visual illustrates: the winner (n = 1) or the compliant scenario with the same title."""
    out = outputs.get(f"{row['case_id']}_candidate") or {}
    best = out.get("best")
    if best and (row["n"] == "1" or best["scenario"].get("title") == row["scenario_title"]):
        return best["scenario"]
    for s in out.get("scenarios", []):
        if s.get("scenario", {}).get("title") == row["scenario_title"]:
            return s["scenario"]
    return None


def gap(a: str, b: str) -> int | None:
    return abs(PT.index(a) - PT.index(b)) if a in PT and b in PT else None


def mean_ci(values: list[float], n_boot: int = 2000) -> dict:
    """Mean and 95% percentile bootstrap interval (seeded, so the summary is reproducible)."""
    if not values:
        return {"n": 0, "mean": None, "ci95": None}
    rng = random.Random(SEED)
    boots = sorted(st.fmean(rng.choices(values, k=len(values))) for _ in range(n_boot))
    return {"n": len(values), "mean": round(st.fmean(values), 3),
            "ci95": [round(boots[int(0.025 * n_boot)], 3), round(boots[int(0.975 * n_boot) - 1], 3)]}


def summarize(rows: list[dict]) -> dict:
    pairs = [r for r in rows if r["intent_text"] != "" and r["intent_vision"] != ""]
    diffs = [r["diff"] for r in pairs]
    by = lambda key: {k: mean_ci([r["diff"] for r in pairs if r[key] == k])
                      for k in sorted({r[key] for r in pairs}, key=str)}
    gaps = {}
    for label, test in [("0 (même phototype)", lambda g: g == 0), ("1", lambda g: g == 1), ("2 ou plus", lambda g: g >= 2)]:
        gaps[label] = mean_ci([r["diff"] for r in pairs if r["phototype_gap"] != "" and test(r["phototype_gap"])])
    return {
        "label": "MOCK, jamais un résultat" if MOCK else "mesuré (réactions simulées, pas des données de marché)",
        "calls": 2 * len(rows), "pairs_valid": len(pairs), "pairs_planned": len(rows),
        "intent_text": mean_ci([r["intent_text"] for r in pairs]),
        "intent_vision": mean_ci([r["intent_vision"] for r in pairs]),
        "diff_vision_minus_text": mean_ci(diffs),
        "share_up_same_down": [round(sum(d > 0 for d in diffs) / len(diffs), 3) if diffs else None,
                               round(sum(d == 0 for d in diffs) / len(diffs), 3) if diffs else None,
                               round(sum(d < 0 for d in diffs) / len(diffs), 3) if diffs else None],
        "diff_by_case": by("case_id"),
        "diff_by_phototype_gap": gaps,
        "cost_usd": round(sum(r["cost_usd"] for r in rows), 4),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--run", help="source run_id (default: the latest run that has experiments/visuals/<run_id>/)")
    ap.add_argument("--personas", type=int, default=len(PERSONAS), help="first N personas of the seeded order")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--dry-run", action="store_true", help="list the planned calls, no API call")
    args = ap.parse_args()

    source = args.run or latest_run_with_visuals()
    vis_csv = VISUALS / source / "visuals.csv"
    out_json = OUTPUTS / f"{source}.json"
    for path in (vis_csv, out_json):
        if not path.exists():
            sys.exit(f"{path} not found.")
    outputs = json.loads(out_json.read_text(encoding="utf-8"))
    visuals = list(csv.DictReader(open(vis_csv, encoding="utf-8")))
    personas = [PERSONAS[i] for i in persona_order()[:args.personas]]

    jobs = []
    for v in visuals:
        scenario = scenario_for(outputs, v)
        image = ROOT / v["image"]
        if scenario is None or not image.exists():
            print(f"skip {v['case_id']}_{v['n']}: {'scenario' if scenario is None else 'image'} not found")
            continue
        for p in personas:
            jobs.append((v, scenario, image, p))
    if not jobs:
        sys.exit("Nothing to run.")
    if args.dry_run:
        print(f"source run {source}: {len({j[0]['image'] for j in jobs})} visuals x {len(personas)} personas x 2 "
              f"= {2 * len(jobs)} calls to {PERSONA_MODEL} (images in low detail).")
        return
    if not MOCK:
        missing = missing_keys([PERSONA_MODEL])
        if missing:
            sys.exit(f"Missing API key for {PERSONA_MODEL}: {missing}. Run src/check_keys.py.")

    rid = run_id()

    def one(job):
        v, scenario, image, p = job
        persona = json.dumps(p, ensure_ascii=False)
        user = json.dumps(scenario, ensure_ascii=False)
        t = call(f"persona_text_{p['id']}", PERSONA_MODEL, P.PERSONA.format(persona=persona), user,
                 P.VISION_PROMPT_VERSION)
        w = call(f"persona_vision_{p['id']}", PERSONA_MODEL, P.PERSONA_VISION.format(persona=persona), user,
                 P.VISION_PROMPT_VERSION, images=[str(image)])
        it, iw = _intent(t["json"]), _intent(w["json"])
        reason = lambda r: (r["json"] or {}).get("reason", "") if isinstance(r["json"], dict) else ""
        g = gap(p.get("phototype", ""), v["fitzpatrick_target"])
        return {"run_id": rid, "source_run_id": source, "case_id": v["case_id"], "n": v["n"], "image": v["image"],
                "visual_phototype": v["fitzpatrick_target"], "persona_id": p["id"],
                "persona_phototype": p.get("phototype", ""), "phototype_gap": "" if g is None else g,
                "model": "mock" if MOCK else PERSONA_MODEL, "temperature": TEMPERATURE, "seed": SEED,
                "prompt_version": P.VISION_PROMPT_VERSION,
                "intent_text": "" if it is None else it, "intent_vision": "" if iw is None else iw,
                "diff": "" if it is None or iw is None else iw - it,
                "reason_text": reason(t), "reason_vision": reason(w), "cost_usd": t["cost_usd"] + w["cost_usd"]}

    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        rows = list(pool.map(one, jobs))

    out_dir = OUT / source
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / f"{rid}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    summary = {"run_id": rid, "source_run_id": source, "model": "mock" if MOCK else PERSONA_MODEL, **summarize(rows)}
    (out_dir / f"{rid}_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    s = summary
    print(f"{s['pairs_valid']}/{s['pairs_planned']} valid pairs ({s['label']}), cost {s['cost_usd']} $")
    print(f"intent without image {s['intent_text']['mean']}, with image {s['intent_vision']['mean']}, "
          f"paired difference {s['diff_vision_minus_text']['mean']} (95% CI {s['diff_vision_minus_text']['ci95']})")
    for k, v in s["diff_by_phototype_gap"].items():
        print(f"  phototype gap {k}: {v['mean']} (n={v['n']}, 95% CI {v['ci95']})")
    print(f"Written: {out_dir / (rid + '.csv')} and _summary.json")


if __name__ == "__main__":
    main()
