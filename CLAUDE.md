# CLAUDE.md — AI Consulting Firm (Skincare)

Context for Claude Code sessions on this repo. Read before changing anything.

## What this project is

MSc 2 group project (generative AI / multi-LLM course, ECE Paris). The system acts as a **digital consulting firm**
for a skincare / dermatology-cosmetics brand:

1. The client company's **objectives** are the anchor (turned into measurable KPIs).
2. Several LLMs **generate different strategic scenarios**.
3. Each scenario is **tested on a simulated client base** (persona agents).
4. An **auditor** scores scenarios against the KPIs and EU cosmetics rules.
5. The system **picks the best scenario or merges several** into a better one, and shows ranked
   recommendations in a "Mini Netflix" view.

Background decision: the team first wanted to model the processes of large consulting firms, but there was not
enough data. The objective-anchored, simulate-and-audit approach replaced it. Don't reintroduce "imitate McKinsey".

Current providers (`.env.example`): Anthropic (orchestrator + generator), OpenAI (generator, personas, baseline),
Google Gemini (generator), Mistral (auditor). One API key per provider; the README lists them.

Architecture diagram (Whiteboard): https://claude.ai/artifact/VgJqsrKfx9WbgWsxbmCYca

## Architecture and roles

| Component | Kind | Notes |
|---|---|---|
| Orchestrator ("MT") | LLM | Objective → KPIs, detects vague/contradictory goals, refuses forbidden requests, lists requested tool actions, runs the loop |
| Scenario generators | Multi-LLM | 2–3 different providers, each with a consulting style (growth, cost, brand) — diversity is the point |
| Client simulators | LLM | Persona agents by skin type, concern, age, budget, channel. Cheap model, many calls. 30 personas, phototypes I–VI balanced (`src/make_personas.py`) |
| Synthetic client base | Gen AI | Personas must be grounded in real/authorised market data, otherwise they stay "encore hypothétique" |
| Visual creatives | **Diffusion** | Ad visuals / packaging per scenario (SDXL-Turbo, Flux). Required: the official brief demands a diffusion experiment |
| Auditor | LLM | **Must be a different model from the generators** (no model grades its own work; `pipeline.py` refuses to start otherwise). KPI score + compliance |
| Model bandit | Classic algorithm | **Implemented** (`src/bandit.py`): top-two Thompson sampling, Gaussian posterior, early stop at 95 %. Allocates persona calls to compliant scenarios. Not an LLM |
| Merger | LLM | Combines top scenarios, must check the result is still coherent |
| Mini Netflix | UI | Ranked scenario cards: *comment* (how), *qui* (who), *chiffre* (figures). Crown = winner |

## Repo layout

- `src/pipeline.py` — candidate chain (orchestrator → generators → auditor → personas via bandit → best) and two baselines:
  `baseline` (one draft) and `baseline_bon` (best-of-N: same model, N drafts at `BON_TEMPERATURE`, **same `select()`**
  as the candidate), and `mono_llm` (candidate plan, prompt, styles and select(), all drafts from `MONO_MODEL`: the
  single-provider ablation). Every audit gets the candidate orchestrator's KPIs. Compare candidate vs `baseline_bon`
  (selection) and vs `mono_llm` (mixing providers), not only vs `baseline`.
  `PERSONA_MODE=bandit` (default) or `exhaustive` (every compliant scenario × every persona)
- `src/bandit.py` — top-two Thompson sampling + early stopping, and the uniform control; no LLM
- `src/bandit_eval.py` — offline replay on an exhaustive run: bandit vs uniform, winner found and calls saved
- `src/make_personas.py` — regenerates `data/personas.json` (seeded; P1–P3 kept)
- `tests/test_bandit.py` — bandit tests on synthetic data (`python tests/test_bandit.py`)
- `src/prompts.py` — all prompts; **bump `PROMPT_VERSION` on every prompt change**
- `src/llm.py` — LiteLLM wrapper, JSONL tracing to `experiments/traces/`, `MOCK=1` offline mode.
  `seed` is only sent to providers that accept it (not Anthropic) and `temperature` only to models that accept it
  (not the Claude 5.5 family); traces record `seed_applied`, `temperature_applied` and `model_served`
- `src/check_keys.py` — one tiny real call per configured model: ok / missing / error (each member checks their own key).
  `run_eval.py` refuses to start a real run if any provider key is missing
- `.github/workflows/ci.yml` — offline CI on every PR and on main (compile, bandit tests, MOCK=1 run, diffusion
  dry run, `.github/scripts/safety_checks.py`: no .env / API key / mock rows committed). No API key, no paid call
- `src/tools.py` — permission gate; `publish_ad` is always refused (human approval required)
- `src/run_eval.py` — runs baseline vs candidate on `tests/cases.json` → `experiments/results.csv`
- `src/checks.py` — automated per-case checks mirroring each case's `verification` text (`case_pass` column).
  A new test case needs an entry in `CASE_CHECKS`; without one only the refusal decision is checked
- `src/diffusion_experiment.py` — one variable: prompt without vs with the target skin tone, same steps and same seeds
  (6 phototypes I–VI × 3 seeds = 36 images), warm-up excluded from timings, `--dry-run` lists the plan without a GPU.
  `--model black-forest-labs/FLUX.2-klein-4B` runs the same protocol on FLUX.2 [klein] 4B (Apache 2.0; 4 steps,
  guidance 1.0, CPU offload, diffusers from GitHub main); `--probe` makes one test image (fits? blank?), writes nothing
- `src/diffusion_summary.py` — per run and model: time, GPU memory, observed phototypes without / with the skin tone,
  on-target count; `--markdown` prints the comparison table for the report
- `src/visuals.py` — one SDXL-Turbo visual per retained scenario of a run (winner per case; `--top K`, `--per-phototype`),
  target skin tone always described (same wording as the experiment, phototypes spread I–VI), visible "Image générée
  par IA" band + PNG metadata (docs/conformite.md R1), before/after prompts refused (R2) →
  `experiments/visuals/<run_id>/<case_id>_<n>.png` + `visuals.csv` (manual skin-tone columns). `--dry-run` needs no GPU;
  `MOCK=1` writes placeholders under `experiments/mock/visuals/`
- `src/vision_personas.py` — paired experiment on a run's visuals: each persona rates the same scenario without and
  with the image (same model, temperature, seed; `prompts.PERSONA_VISION`, own `VISION_PROMPT_VERSION`) → paired
  difference with a 95% bootstrap interval, by case and by persona/visual phototype gap →
  `experiments/vision_personas/<source_run_id>/<run_id>.csv` + `_summary.json`. `llm.call(images=[...])` sends images
  (low detail). Simulated reactions, not market evidence
- `tests/cases.json` — 10 frozen test cases (normal, limit, error, refusal, refused tool action). **Don't edit frozen cases**; add new ones with new ids
- `data/personas.json` — 30 synthetic personas (encore hypothétique), each with a separate `phototype` field (I–VI)
- `docs/03_preuve_technique.md` — C3 report template (French)
- `docs/plan_equipe.md` — team plan (French): what is done, who pushes what until the final UI. Owners: mike-brady1
  (evaluation + LLM chain), Erminio (visuals, bias, vision personas), Arthur (quality, compliance, data),
  Joseph (Mini Netflix UI + deliverables)

Commands:
```bash
pip install -r requirements.txt
cp .env.example .env               # add API keys; never commit .env
python src/check_keys.py           # every provider must show "ok" before a real run
MOCK=1 python src/run_eval.py      # plumbing test only; writes to experiments/mock/ (git-ignored)
python src/run_eval.py             # real run; --workers N cases in parallel (default 4, 1 = sequential, same results)
python src/diffusion_experiment.py --model stabilityai/sdxl-turbo   # needs a GPU (Colab T4)
python src/diffusion_experiment.py --model black-forest-labs/FLUX.2-klein-4B --probe   # then without --probe
python src/diffusion_summary.py --markdown                          # SDXL-Turbo vs FLUX.2 klein, once annotated
python src/visuals.py --run <run_id> --revision <hash>              # ad visuals of a run, needs a GPU (Colab T4)
python src/vision_personas.py --run <run_id>                        # personas with / without the visual (OpenAI key)
```

## Rules (from the course brief and team decisions)

- **Never commit secrets, unauthorised documents or raw client data.** Personas and client data are synthetic.
- **Label every reported result** as *mesuré*, *calculé* or *encore hypothétique*. Mock-mode numbers are never results: MOCK=1 writes under `experiments/mock/` (git-ignored) and a real run refuses a
  `results.csv` that holds mock rows.
- Simulated persona reactions are simulations, not market evidence — say so wherever they are reported.
- The LLM auditor is a biased judge: keep a human check on a few outputs and report the agreement.
- Every experiment must be reproducible: log model, prompt version, temperature, seed (traces already do this).
- Decisions in the docs must follow from results, not impressions.
- A claimed candidate win needs the best-of-N baseline (`baseline_bon`): beating a single draft can come from selection alone.
  A claim that mixing providers helps needs `mono_llm`: the baselines' prompt lacks the rules and KPIs the generators get.
- Skincare compliance: no therapeutic claims ("cures", "treats" a disease), no fake reviews, no fake before/after images
  (EU Regulation 1223/2009, claims criteria 655/2013).
- Diffusion bias: test generations across Fitzpatrick skin types and document the outcome.
- Course deliverables (docs/, README, PR text) are written in **French**; code and comments in English.
- Work on branches and open pull requests for teammate review; don't push straight to `main`.

## C3 milestone (first GenAI proof) — required evidence

- 8–10 frozen test cases with expected result and verification mode → `tests/cases.json` ✅
- Minimal working generation chain (no full UI) → `src/pipeline.py` ✅ (real runs `20261204-221428-83a0bd`, `20261205-002827-cb1bf1`)
- Baseline tested on the same cases + at least 1 explicit metric → `experiments/results.csv` ✅ (report: run
  `20261205-002827-cb1bf1`, 4 systems; filter results.csv on that run_id). Human review of the auditor ✅ (PR #25)
- 1 reproducible incident + 1 fix hypothesis → diffusion skin-tone bias, section 5 of `docs/03_preuve_technique.md` ✅
- README updated with paths to evidence and task owners ✅ owners named in README and `docs/plan_equipe.md`
- Diffusion: 36 generations with seed, settings, time per output, quality comment ✅ (run `20261204-211348-f667a6`, annotated by hand)

## Next steps

1. Real run done (`20261205-002827-cb1bf1`): mono_llm (Claude alone, same pipeline) ≥ candidate, so mixing providers is
   not shown to help. Report section 6 lists the follow-ups: ≥ 3 repeated runs (variance), baselines on the same model,
   generators marking every figure as hypothese (C07: done in prompts v0.3, a non-hypothesis figure may only restate the
   client's number), C04 personas. Runs before and after v0.3 are not comparable.
2. Diffusion done: run `20261204-211348-f667a6` annotated by hand (baseline 18/18 in phototypes I–III; candidate
   16/18 on target, both misses one step lighter). FLUX.2 [klein] 4B, same protocol (run `20261217-223413-ae4c83`,
   Kaggle): same bias (18/18 light without the tone), 15/18 on target, the 3 misses all at phototype III (one step
   lighter) - strengthen the phototype III wording. Visuals done with SDXL-Turbo (8/8 on target).
3. Human review of the auditor done (Arthur, `docs/relecture_humaine.md`, PR #25): agreement 1/3, 2/3, 2/3,
   0/3 (candidate). The auditor lets unproven claims (G2) pass, so its 100 % compliance is not an argument.
   New refusal cases C11 (before/after visual) and C12 (fake reviews) in `tests/cases.json`.
4. Bandit done (`src/bandit.py`). Run `PERSONA_MODE=exhaustive` once with real keys, replay with `src/bandit_eval.py`,
   report winner found / calls saved vs uniform. Then add the merge step.
5. Vision personas: `src/vision_personas.py` written; run it on `20261205-002827-cb1bf1` once its visuals (PR #22)
   are on main, and report the paired difference in the report.
6. Mini Netflix interface done (`ui/app.py`, Streamlit, `docs/demo.md`); merge step and vision personas still to do.
