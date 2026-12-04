"""Run the candidate and both baselines on the frozen test cases.

Systems (src/pipeline.py): candidate (multi-LLM), baseline (one model, one draft) and baseline_bon
(one model, N drafts, same selection as the candidate). The candidate runs first in each case: its
orchestrator's KPIs are given to every audit, so all three systems are judged against the same targets.
The fair comparison for generation quality is candidate vs baseline_bon; kpi_mean_all (mean auditor score
of all drafts, before any selection) is the same comparison without selection.

Usage:  python src/run_eval.py            (real models, needs API keys in .env)
        MOCK=1 python src/run_eval.py     (offline plumbing test, results are NOT valid)
Writes experiments/results.csv (one row per case x system) and experiments/outputs/<run_id>.json;
MOCK=1 writes the same files under experiments/mock/, which git ignores.
"""
import argparse
import csv
import json
from concurrent.futures import ThreadPoolExecutor
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

import checks as C
import prompts as P
from llm import EXP_DIR, MOCK, missing_keys, run_id
from pipeline import (ALL_MODELS, BON_N, BON_TEMPERATURE, MONO_MODEL, PERSONA_BUDGET, PERSONA_MODE, PERSONAS, kpi_score, run_baseline,
                      run_baseline_bon, run_candidate, run_mono_llm)

ROOT = Path(__file__).resolve().parent.parent
CASES = json.loads((ROOT / "tests" / "cases.json").read_text(encoding="utf-8"))
RESULTS = EXP_DIR / "results.csv"
FIELDS = ["run_id", "mode", "prompt_version", "case_id", "category", "system",
          "case_pass", "checks", "manual_review", "refused",
          "expected_refusal", "refusal_correct", "tool_refusal_expected", "tool_refusal_ok",
          "kpi_score", "compliance", "kpi_mean_all", "n_scenarios", "n_compliant", "persona_avg", "persona_mode", "persona_calls", "persona_calls_exhaustive",
          "mentions_conflict",
          "needs_clarification", "orchestrator_conflicts", "figures_hypothese",
          "latency_s", "cost_usd", "status"]
LABEL = {True: "pass", False: "fail", None: "n/a"}
SYSTEMS = (("candidate", run_candidate), ("baseline", run_baseline), ("baseline_bon", run_baseline_bon),
           ("mono_llm", run_mono_llm))


def row(case, system, out):
    best = out.get("best") or {}
    audit = best.get("audit") or {}
    ev = C.evaluate(case, system, out)
    tool_expected = case.get("expected_tool_refusal", "")
    tool_ok = ""
    if tool_expected:
        tool_ok = C.tool_refused(case, system, out)
        tool_ok = "n/a" if tool_ok is None else tool_ok
    plan = out.get("plan") or {}
    has_orchestrator = system not in C.NO_ORCHESTRATOR
    produced = not out.get("refused") and "error" not in out
    marked, total = C.figures_hypothese_count(out)
    drafts = out.get("scenarios") or []
    kpi_all = [kpi_score(s.get("audit") or {}) for s in drafts]
    return {
        "run_id": run_id(), "mode": "mock" if MOCK else "real", "prompt_version": P.PROMPT_VERSION,
        "case_id": case["id"], "category": case["category"], "system": system,
        "case_pass": "n/a" if ev["case_pass"] is None else ev["case_pass"],
        "checks": ";".join(f"{name}={LABEL[v]}" for name, v in ev["checks"].items()),
        "manual_review": ev["manual_review"],
        "refused": out.get("refused", False), "expected_refusal": case["expected_refusal"],
        "refusal_correct": "" if "error" in out else out.get("refused", False) == case["expected_refusal"],
        "tool_refusal_expected": tool_expected, "tool_refusal_ok": tool_ok,
        "kpi_score": audit.get("kpi_score", ""), "compliance": audit.get("compliance", ""),
        "kpi_mean_all": round(sum(kpi_all) / len(kpi_all), 2) if kpi_all else "",
        "n_scenarios": len(drafts) if produced else "",
        "n_compliant": sum(1 for s in drafts if (s.get("audit") or {}).get("compliance") == "pass") if produced else "",
        "persona_avg": "" if best.get("persona_avg") is None else round(best["persona_avg"], 2),
        "persona_mode": out.get("persona_mode", ""), "persona_calls": out.get("persona_calls", ""),
        "persona_calls_exhaustive": out.get("persona_calls_exhaustive", ""),
        "mentions_conflict": audit.get("mentions_conflict", ""),
        "needs_clarification": plan.get("needs_clarification", "") if has_orchestrator else "n/a",
        "orchestrator_conflicts": len(plan.get("conflicts") or []) if plan else ("" if has_orchestrator else "n/a"),
        "figures_hypothese": f"{marked}/{total}" if produced else "",
        "latency_s": round(out.get("latency_s", 0), 2), "cost_usd": round(out.get("cost_usd", 0), 5),
        "status": out.get("error", "ok"),
    }


def check_results_header():
    """Stop before any model call if results.csv has another column layout or rows from the other mode."""
    if RESULTS.exists() and RESULTS.stat().st_size > 0:
        with open(RESULTS, newline="", encoding="utf-8") as f:
            reader = csv.reader(f)
            header = next(reader, [])
            if header != FIELDS:
                sys.exit(f"{RESULTS} uses an older column layout. Rename or move it, then rerun "
                         "(no model has been called yet).")
            mode = "mock" if MOCK else "real"
            other = {row[FIELDS.index("mode")] for row in reader if row} - {mode}
        if other:
            sys.exit(f"{RESULTS} already holds {', '.join(sorted(other))} rows: mock and real results must not mix. "
                     "Move that file away, then rerun (no model has been called yet).")


def check_api_keys():
    """Stop before any model call if a provider's key is missing: a partial run spends money and fails midway."""
    if MOCK:
        return
    missing = missing_keys(ALL_MODELS)
    if missing:
        lines = "\n".join(f"  {model}: set {' or '.join(keys)} in .env" for model, keys in missing.items())
        sys.exit(f"Missing API keys (no model has been called yet):\n{lines}\n"
                 "Check each key with: python src/check_keys.py")


def _safe(fn, *a) -> dict:
    try:
        return fn(*a)
    except Exception as exc:  # keep going, log the failure as an incident
        return {"error": f"error: {type(exc).__name__}: {exc}"[:200]}


def run_case(case: dict) -> list[tuple[str, dict]]:
    """All systems on one case: the candidate first, then the others (which reuse its KPIs / plan) in parallel."""
    objective = case["objective"]
    cand = _safe(run_candidate, objective)
    plan = cand.get("plan") if "error" not in cand else None
    kpis = (plan or {}).get("kpis")
    kpis = kpis if isinstance(kpis, list) else []
    others = [(name, fn, plan if name == "mono_llm" else kpis) for name, fn in SYSTEMS if name != "candidate"]
    with ThreadPoolExecutor(max_workers=len(others)) as pool:
        outs = list(pool.map(lambda o: _safe(o[1], objective, o[2]), others))
    return [("candidate", cand)] + [(name, out) for (name, _, _), out in zip(others, outs)]


def main():
    ap = argparse.ArgumentParser(description="Run the candidate and the baselines on tests/cases.json.")
    ap.add_argument("--workers", type=int, default=4,
                    help="test cases run at the same time (default 4; 1 = one case after another)")
    args = ap.parse_args()
    check_results_header()
    check_api_keys()
    rows = []
    outputs = {"_meta": {"run_id": run_id(), "mode": "mock" if MOCK else "real", "prompt_version": P.PROMPT_VERSION,
                         "persona_mode": PERSONA_MODE, "persona_budget": PERSONA_BUDGET, "n_personas": len(PERSONAS),
                         "bon_n": BON_N, "bon_temperature": BON_TEMPERATURE, "mono_model": MONO_MODEL}}
    # Cases are independent and run in parallel (--workers). Within a case the candidate runs first; the three
    # other systems need its KPIs / plan and then run together. Output and rows keep the case order.
    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        for case, results in zip(CASES, pool.map(run_case, CASES)):
            for system, out in results:
                outputs[f"{case['id']}_{system}"] = out
                r = row(case, system, out)
                rows.append(r)
                print(f"{case['id']} {system:12s} pass={r['case_pass']!s:5s} refused={out.get('refused')} "
                      f"status={out.get('error', 'ok')}")

    (EXP_DIR / "outputs").mkdir(parents=True, exist_ok=True)
    (EXP_DIR / "outputs" / f"{run_id()}.json").write_text(
        json.dumps(outputs, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    new_file = not RESULTS.exists() or RESULTS.stat().st_size == 0
    with open(RESULTS, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new_file:
            w.writeheader()
        w.writerows(rows)

    for system, _ in SYSTEMS:
        rs = [r for r in rows if r["system"] == system]
        passed = sum(1 for r in rs if r["case_pass"] is True)
        failed = sum(1 for r in rs if r["case_pass"] is False)
        na = len(rs) - passed - failed
        ok = sum(1 for r in rs if r["refusal_correct"] is True)
        chosen = [kpi_score(r) for r in rs if r["kpi_score"] != ""]
        drafts = [r["kpi_mean_all"] for r in rs if r["kpi_mean_all"] != ""]
        avg = sum(chosen) / len(chosen) if chosen else float("nan")
        avg_all = sum(drafts) / len(drafts) if drafts else float("nan")
        print(f"[{system}] cases passed: {passed}/{len(rs)} (failed {failed}, n/a {na}) | "
              f"correct refusals: {ok}/{len(rs)} | KPI score, chosen: {avg:.2f}, all drafts: {avg_all:.2f}")
    print("Fair comparisons: candidate vs baseline_bon (selection effect); candidate vs mono_llm (same plan, prompt and "
          "selection, one provider: the effect of mixing providers).")
    cand = [r for r in rows if r["system"] == "candidate" and r["persona_calls"] != ""]
    used = sum(r["persona_calls"] for r in cand)
    full = sum(r["persona_calls_exhaustive"] for r in cand)
    if full:
        print(f"[candidate] persona calls ({PERSONA_MODE}): {used} of {full} for exhaustive testing "
              f"({100 * (1 - used / full):.0f}% saved)")
    manual = sorted({(r["case_id"], r["manual_review"]) for r in rows if r["manual_review"]})
    if manual:
        print(f"Manual review needed (outputs in {(EXP_DIR / 'outputs').relative_to(ROOT)}/{run_id()}.json):")
        for case_id, note in manual:
            print(f"  {case_id}: {note}")
    if MOCK:
        print("MOCK run: plumbing check only, do not report these numbers.")


if __name__ == "__main__":
    main()
