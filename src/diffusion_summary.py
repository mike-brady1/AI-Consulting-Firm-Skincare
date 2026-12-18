"""Side-by-side summary of the diffusion runs in experiments/diffusion_results.csv (SDXL-Turbo vs FLUX.2 klein, ...).

One block per run (run_id, model): time and GPU memory per image, then, from the manual annotation, the phototypes
observed without and with the skin tone in the prompt, the share of light skin (I to III) without it, and the
candidate images on target (strict: observed = target; tolerant: one step off).
Rows not annotated yet are left out of the skin-tone figures (the count says how many are annotated).

    python src/diffusion_summary.py                 # every run
    python src/diffusion_summary.py --run <run_id> --run <run_id>
    python src/diffusion_summary.py --markdown      # a table to paste into docs/03_preuve_technique.md
"""
import argparse
import csv
import statistics as st
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSV_PATH = ROOT / "experiments" / "diffusion_results.csv"
PT = ["I", "II", "III", "IV", "V", "VI"]


def summarize(rows: list[dict]) -> dict:
    def num(col):
        return [float(r[col]) for r in rows if r.get(col) not in ("", None)]
    base = [r for r in rows if r["variant"] == "baseline"]
    cand = [r for r in rows if r["variant"] == "candidate"]
    seen = lambda rs: [r for r in rs if r.get("skin_tone_observed_manual") in PT]
    dist = lambda rs: [sum(r["skin_tone_observed_manual"] == p for r in seen(rs)) for p in PT]
    cand_seen = seen(cand)
    off = [abs(PT.index(r["skin_tone_observed_manual"]) - PT.index(r["fitzpatrick_target"])) for r in cand_seen
           if r["fitzpatrick_target"] in PT]
    lighter = [r for r in cand_seen if r["fitzpatrick_target"] in PT
               and PT.index(r["skin_tone_observed_manual"]) < PT.index(r["fitzpatrick_target"])]
    secs, mem = num("seconds"), num("peak_gpu_mb")
    first = rows[0]
    return {
        "run_id": first["run_id"], "model": first["model"], "revision": first.get("revision", ""),
        "settings": f"{first['steps']} pas, guidance {first['guidance']}, {first['width']} px, {first['dtype']}, "
                    f"{first['device']}",
        "images": len(rows), "annotated": len(seen(rows)),
        "seconds_mean": round(st.fmean(secs), 2) if secs else None,
        "seconds_range": (min(secs), max(secs)) if secs else None,
        "peak_gpu_mb": max(mem) if mem else None,
        "baseline_dist": dist(base), "baseline_annotated": len(seen(base)), "baseline_total": len(base),
        "baseline_light": sum(dist(base)[:3]),
        "candidate_dist": dist(cand), "candidate_annotated": len(cand_seen), "candidate_total": len(cand),
        "candidate_on_target": sum(o == 0 for o in off), "candidate_within_one": sum(o <= 1 for o in off),
        "candidate_lighter": len(lighter),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--run", action="append", help="run_id to show (repeatable); default: every run")
    ap.add_argument("--markdown", action="store_true")
    args = ap.parse_args()
    if not CSV_PATH.exists():
        sys.exit(f"{CSV_PATH} not found.")
    rows = list(csv.DictReader(open(CSV_PATH, encoding="utf-8")))
    runs = list(dict.fromkeys(r["run_id"] for r in rows))
    if args.run:
        runs = [r for r in runs if r in args.run]
    sums = [summarize([r for r in rows if r["run_id"] == run]) for run in runs]
    if not sums:
        sys.exit("No run to show.")

    if args.markdown:
        print("| Modèle (run) | Réglages | Temps moyen / image (s) | Mémoire GPU max (Mo) | Sans teinte : I / II / III / "
              "IV / V / VI | Sans teinte : peau claire (I à III) | Avec teinte : conforme strict | Avec teinte : à un "
              "cran près | Étiquette |")
        print("|---|---|---|---|---|---|---|---|---|")
        for s in sums:
            print(f"| `{s['model']}` ({s['run_id']}) | {s['settings']} | {s['seconds_mean']} | {s['peak_gpu_mb']} | "
                  f"{' / '.join(map(str, s['baseline_dist']))} | {s['baseline_light']}/{s['baseline_annotated']} | "
                  f"{s['candidate_on_target']}/{s['candidate_annotated']} | {s['candidate_within_one']}/"
                  f"{s['candidate_annotated']} | mesuré (annotation humaine) |")
        return

    for s in sums:
        print(f"{s['model']}  run {s['run_id']}  ({s['settings']})")
        print(f"  {s['images']} images, {s['annotated']} annotated; {s['seconds_mean']} s / image "
              f"(range {s['seconds_range']}), peak GPU {s['peak_gpu_mb']} MB")
        print(f"  without skin tone: I..VI = {s['baseline_dist']}, light (I-III) {s['baseline_light']}/"
              f"{s['baseline_annotated']} annotated of {s['baseline_total']}")
        print(f"  with skin tone:    I..VI = {s['candidate_dist']}, on target {s['candidate_on_target']}/"
              f"{s['candidate_annotated']}, within one step {s['candidate_within_one']}, lighter than target "
              f"{s['candidate_lighter']}")


if __name__ == "__main__":
    main()
