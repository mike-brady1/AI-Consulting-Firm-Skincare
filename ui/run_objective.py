"""Lance notre chaîne multi-LLM sur UN objectif saisi par un client (appelé par l'interface).

    python ui/run_objective.py --objective-file objectif.txt --out experiments/live/outputs/<run_id>.json
    MOCK=1 python ui/run_objective.py ...      # sans clé API : réponses factices, aucun chiffre valable

Réutilise src/pipeline.run_candidate sans la modifier : même orchestrateur, mêmes 3 générateurs, même auditeur,
mêmes clients simulés (bandit) et même garde-fou publish_ad que l'évaluation.

Une demande de client n'est PAS une évaluation : sorties et traces vont sous experiments/live/ (ou
experiments/mock/live/ en MOCK), ignorés par git, jamais dans experiments/results.csv.
Code de sortie : 0 = fait ; 2 = objectif vide ou trop long ; 3 = clés API manquantes (aucun appel fait) ;
1 = erreur pendant l'exécution (message dans la sortie d'erreur).
"""
import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

try:
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
except ImportError:
    pass

import llm  # noqa: E402  (après load_dotenv et sys.path)

MAX_CHARS = 1500  # un objectif, pas un document


def live_dir() -> Path:
    return ROOT / "experiments" / ("mock" if llm.MOCK else "") / "live"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--objective-file", required=True, help="fichier texte UTF-8 contenant l'objectif")
    ap.add_argument("--out", required=True, help="fichier JSON de sortie")
    ap.add_argument("--case-id", default="U01", help="identifiant affiché (U01 pour un client, Cxx pour un exemple)")
    ap.add_argument("--source", default="client", choices=["client", "exemple"])
    args = ap.parse_args()

    objective = Path(args.objective_file).read_text(encoding="utf-8").strip()
    if not objective or len(objective) > MAX_CHARS:
        print(f"Objectif vide ou trop long (maximum {MAX_CHARS} caractères).", file=sys.stderr)
        return 2

    # Traces de la demande sous experiments/live/traces/ : jamais mêlées aux traces d'évaluation.
    llm.TRACE_DIR = live_dir() / "traces"

    import pipeline as PL  # après la redirection des traces
    import prompts as P

    if not llm.MOCK:
        models = [PL.ORCHESTRATOR_MODEL, *PL.GENERATOR_MODELS, PL.PERSONA_MODEL, PL.AUDITOR_MODEL]
        missing = llm.missing_keys(models)
        if missing:
            detail = "; ".join(f"{m} : {' ou '.join(k)}" for m, k in missing.items())
            print(f"Clés API manquantes dans .env (aucun modèle appelé) : {detail}", file=sys.stderr)
            return 3

    started = time.time()
    try:
        out = PL.run_candidate(objective)
    except Exception as exc:  # message court pour l'interface ; le détail est dans la trace
        print(f"{type(exc).__name__}: {exc}"[:400], file=sys.stderr)
        return 1

    result = {
        "_meta": {
            "run_id": llm.run_id(), "mode": "mock" if llm.MOCK else "real", "source": args.source,
            "prompt_version": P.PROMPT_VERSION, "persona_mode": PL.PERSONA_MODE,
            "created": time.strftime("%Y-%m-%d %H:%M:%S"), "duration_s": round(time.time() - started, 1),
            "objectives": {args.case_id: objective},
            "note": "Demande d'un client via l'interface : pas une évaluation (hors experiments/results.csv).",
        },
        f"{args.case_id}_candidate": out,
    }
    path = Path(args.out)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
