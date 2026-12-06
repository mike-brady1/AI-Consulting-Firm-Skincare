"""Check each provider's API key with one tiny real call. Run it with only your own key in .env.

Usage:  python src/check_keys.py
For every model configured in .env (or the defaults in src/pipeline.py): "ok", "missing" (key not set),
or "error" (the provider refused the call: wrong key, no credit, model not available...).
Each call costs a fraction of a cent. The key itself is never printed.
Exit code 0 only when every key is present and works, which is what python src/run_eval.py needs.
"""
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
ENV_FILE = Path(__file__).resolve().parent.parent / ".env"
try:
    from dotenv import load_dotenv
    load_dotenv(ENV_FILE)
    DOTENV = True
except ImportError:
    DOTENV = False
os.environ.setdefault("RUN_ID", time.strftime("keycheck-%Y%m%d-%H%M%S"))

from llm import MOCK, call, missing_keys  # noqa: E402
from pipeline import ALL_MODELS  # noqa: E402

PROMPT = 'Réponds uniquement avec ce JSON : {"ok": true}'


def main():
    if MOCK:
        sys.exit("MOCK=1 is set: unset it to test real keys.")
    if not ENV_FILE.exists():
        print("No .env file in the project folder: create it with  cp .env.example .env  then add your key(s).")
    elif not DOTENV:
        print(".env exists but python-dotenv is not installed, so it is not read: python -m pip install python-dotenv")
    missing = missing_keys(ALL_MODELS)
    all_ok = True
    for model in ALL_MODELS:
        if model in missing:
            print(f"missing  {model:34s} set {' or '.join(missing[model])} in .env")
            all_ok = False
            continue
        try:
            r = call("key_check", model, "Tu es un test de connexion.", PROMPT, "key-check")
            print(f"ok       {model:34s} {r['latency_s']:.1f}s, {r['cost_usd']:.5f} $")
        except Exception as exc:  # report and keep checking the other providers
            print(f"error    {model:34s} {type(exc).__name__}: {str(exc).splitlines()[0][:160]}")
            all_ok = False
    print("All keys work: python src/run_eval.py can run." if all_ok else
          "Not ready for a full run: every key above must show ok in the same .env.")
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
