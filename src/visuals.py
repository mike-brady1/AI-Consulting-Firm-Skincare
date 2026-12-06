"""One ad visual per retained scenario, with the skin-tone fix and the AI label.

Reads the outputs of a pipeline run (experiments/outputs/<run_id>.json), takes the scenarios that the candidate
chain retained (the winner of each case, or the top K compliant ones with --top K) and generates one image each with
SDXL-Turbo.

Skin-tone fix (diffusion experiment, report section 5): without a described skin tone the model drew light skin on
18/18 images; with the tone described, 16/18 matched the target. So every prompt here describes the target phototype,
with the same wording as src/diffusion_experiment.py. Phototypes are spread evenly over the visuals of a run
(round robin I..VI), or --per-phototype makes one visual per phototype for each scenario.

AI labelling (docs/conformite.md, R1 and R2):
- visible: a band "Image générée par IA" at the bottom of every image;
- machine-readable: PNG text chunks ai_generated=true, generator model, revision, seed, prompt, source run;
- never a before/after visual: prompts are built from fixed parts only, and a guard refuses any prompt that
  mentions before / after.

Outputs:
    experiments/visuals/<run_id>/<case_id>_<n>.png     (n = rank of the scenario, 1 = winner;
                                                        _<phototype> added with --per-phototype)
    experiments/visuals/<run_id>/visuals.csv           one row per image, with empty columns for the manual
                                                        skin-tone check (skin_tone_observed_manual, skin_tone_ok_manual)
MOCK=1 writes placeholder images (no model, no GPU) under experiments/mock/visuals/<run_id>/, which git ignores.

Usage:
    python src/visuals.py --dry-run                         # latest run: list the planned prompts, no GPU
    python src/visuals.py --run 20261205-002827-cb1bf1 --revision <hash>    # on a GPU (Colab T4)
    MOCK=1 python src/visuals.py                            # placeholder images, for the interface and CI
"""
import argparse
import csv
import json
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from diffusion_experiment import PHOTOTYPES  # same skin-tone wording as the measured experiment  # noqa: E402

MOCK = os.getenv("MOCK", "0") == "1"
ROOT = Path(__file__).resolve().parent.parent
EXP = ROOT / "experiments" / ("mock" if MOCK else "")
OUTPUTS = EXP / "outputs"
VISUALS = EXP / "visuals"

AI_LABEL = "Image générée par IA"
SYSTEM = "candidate"
BASE_SEED = 20000

# Product noun from French keywords of the scenario (title + how + channels); default: a cream jar.
PRODUCTS = [
    (r"\bspf\b|solaire|écran", "a minimalist white sunscreen tube"),
    (r"sérum|serum", "a minimalist glass serum bottle with a dropper"),
    (r"nettoyant|démaquill|gel lavant", "a minimalist cleanser pump bottle"),
    (r"baume", "a minimalist balm jar"),
    (r"contour des yeux", "a minimalist eye cream tube"),
]
DEFAULT_PRODUCT = "a minimalist white skincare cream jar"
# Mood from the consulting style of the generator (src/prompts.py, GENERATOR_STYLES).
MOODS = {
    "stratège croissance": "bright and energetic lifestyle mood",
    "optimiseur de coûts": "simple, clean and honest everyday mood",
    "stratège de marque": "premium, calm editorial mood",
}
DEFAULT_MOOD = "clean and calm mood"
FORBIDDEN = re.compile(r"\b(before|after|avant|après)\b", re.I)  # R2: never a before/after visual

FIELDS = ["source_run_id", "case_id", "n", "is_winner", "scenario_title", "generator", "style", "fitzpatrick_target",
          "seed", "steps", "model", "revision", "torch_version", "diffusers_version", "seconds", "image", "prompt",
          "skin_tone_observed_manual", "skin_tone_ok_manual", "quality_note"]


def latest_run() -> str:
    runs = sorted(OUTPUTS.glob("*.json"))
    if not runs:
        sys.exit(f"No run in {OUTPUTS}: run src/run_eval.py first, or pass --run.")
    return runs[-1].stem


def retained(outputs: dict, top: int) -> list[dict]:
    """Scenarios to illustrate, case by case: the winner first, then the next compliant ones by combined score."""
    picks = []
    for key in sorted(k for k in outputs if k.endswith("_" + SYSTEM)):
        out = outputs[key]
        best = out.get("best")
        if out.get("refused") or not best:
            continue  # refused request (C08, C09): nothing to illustrate
        same = lambda a: (a.get("generator"), a.get("style"), a["scenario"].get("title")) == \
            (best.get("generator"), best.get("style"), best["scenario"].get("title"))
        others = sorted((s for s in out.get("scenarios", []) if s.get("compliant") and not same(s)),
                        key=lambda s: -(s.get("combined") or 0))
        for n, s in enumerate([best, *others][:top], start=1):
            picks.append({"case_id": key.split("_")[0], "n": n, "is_winner": n == 1, "raw": s})
    return picks


def text_of(scenario: dict) -> str:
    parts = [scenario.get("title", ""), *scenario.get("how", []), *scenario.get("channels", [])]
    return " ".join(p for p in parts if isinstance(p, str)).lower()


def person(scenario: dict) -> str:
    """'woman', or an age hint read from 'who' (e.g. '18-25 ans', '45 ans et plus'); English, for the model."""
    who = " ".join(w for w in scenario.get("who", []) if isinstance(w, str)).lower()
    matches = re.findall(r"\b(\d{2})\s*(?:-|–|à)\s*\d{2}\s*ans|\b(\d{2})\s*ans et plus", who)
    ages = [int(low or plus) for low, plus in matches]
    if not ages:
        return "woman"
    age = min(ages)
    return "young woman" if age < 30 else "woman in her thirties" if age < 40 else "mature woman"


def build_prompt(scenario: dict, style: str, skin: str) -> str:
    text = text_of(scenario)
    product = next((p for pattern, p in PRODUCTS if re.search(pattern, text)), DEFAULT_PRODUCT)
    mood = MOODS.get(style, DEFAULT_MOOD)
    prompt = (f"{product}, clean beauty advertisement photo, soft studio light, {mood}, "
              f"{person(scenario)} with {skin} applying the product on her face")
    if FORBIDDEN.search(prompt):
        raise ValueError(f"before/after wording refused (docs/conformite.md R2): {prompt}")
    return prompt


def plan(outputs: dict, top: int, per_phototype: bool) -> list[dict]:
    jobs = []
    for i, pick in enumerate(retained(outputs, top)):
        raw = pick["raw"]
        types = PHOTOTYPES if per_phototype else [PHOTOTYPES[i % len(PHOTOTYPES)]]
        for fitz, skin in types:
            case_num = int(re.sub(r"\D", "", pick["case_id"]) or 0)
            seed = BASE_SEED + 100 * case_num + 10 * pick["n"] + [p for p, _ in PHOTOTYPES].index(fitz)
            suffix = f"_{fitz}" if per_phototype else ""
            jobs.append({
                "case_id": pick["case_id"], "n": pick["n"], "is_winner": pick["is_winner"],
                "scenario_title": raw["scenario"].get("title", ""), "generator": raw.get("generator", ""),
                "style": raw.get("style", ""), "fitzpatrick_target": fitz, "seed": seed,
                "file": f"{pick['case_id']}_{pick['n']}{suffix}.png",
                "prompt": build_prompt(raw["scenario"], raw.get("style", ""), skin),
            })
    return jobs


def label_font(size: int):
    """A TrueType font that has the accents of the label; Pillow's built-in font has none."""
    from PIL import ImageFont

    candidates = ["DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                  "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf", "arial.ttf",
                  "/System/Library/Fonts/Supplemental/Arial.ttf"]
    try:  # matplotlib ships DejaVu Sans (installed on Colab)
        from matplotlib import font_manager
        candidates.insert(0, font_manager.findfont("DejaVu Sans", fallback_to_default=True))
    except Exception:
        pass
    for c in candidates:
        try:
            return ImageFont.truetype(c, size), AI_LABEL
        except OSError:
            continue
    try:
        font = ImageFont.load_default(size=size)
    except TypeError:  # Pillow < 10.1
        font = ImageFont.load_default()
    return font, "Image generee par IA"  # built-in font: no accents


def label(image, meta: dict, path: Path) -> None:
    """R1: visible band + machine-readable PNG text chunks."""
    from PIL import Image, ImageDraw, ImageFont, PngImagePlugin

    w, h = image.size
    band = max(22, h // 18)
    out = Image.new("RGB", (w, h + band), (255, 255, 255))
    out.paste(image, (0, 0))
    draw = ImageDraw.Draw(out)
    font, text = label_font(int(band * 0.55))
    box = draw.textbbox((0, 0), text, font=font)
    draw.text(((w - (box[2] - box[0])) / 2, h + (band - (box[3] - box[1])) / 2 - box[1]), text,
              fill=(40, 40, 40), font=font)
    info = PngImagePlugin.PngInfo()
    info.add_text("ai_generated", "true")
    info.add_text("ai_label", AI_LABEL)
    for k, v in meta.items():
        info.add_text(k, str(v))
    out.save(path, pnginfo=info)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--run", help="run_id of experiments/outputs/<run_id>.json (default: the latest)")
    ap.add_argument("--top", type=int, default=1, help="scenarios per case: 1 = the winner only")
    ap.add_argument("--per-phototype", action="store_true", help="one visual per phototype I..VI for each scenario")
    ap.add_argument("--model", default="stabilityai/sdxl-turbo")
    ap.add_argument("--revision", default=None, help="model commit hash (pins the weights)")
    ap.add_argument("--steps", type=int, default=4)
    ap.add_argument("--size", type=int, default=512)
    ap.add_argument("--dry-run", action="store_true", help="print the planned visuals and prompts, no model")
    args = ap.parse_args()

    run_id = args.run or latest_run()
    src = OUTPUTS / f"{run_id}.json"
    if not src.exists():
        sys.exit(f"{src} not found.")
    outputs = json.loads(src.read_text(encoding="utf-8"))
    jobs = plan(outputs, args.top, args.per_phototype)
    if not jobs:
        sys.exit(f"No retained scenario of '{SYSTEM}' in {src}.")

    if args.dry_run:
        for j in jobs:
            print(f"{j['file']:14s} {j['fitzpatrick_target']:3s} seed={j['seed']}  {j['prompt']}")
        print(f"{len(jobs)} visuals from run {run_id} (mode {outputs.get('_meta', {}).get('mode', '?')}).")
        return

    out_dir = VISUALS / run_id
    out_dir.mkdir(parents=True, exist_ok=True)
    versions = {"torch_version": "", "diffusers_version": ""}
    if MOCK:
        from PIL import Image, ImageDraw

        def generate(prompt, seed):  # placeholder: says MOCK on the image itself
            img = Image.new("RGB", (args.size, args.size), (232, 214, 200))
            font, _ = label_font(args.size // 10)
            ImageDraw.Draw(img).text((args.size // 2, args.size // 2), "MOCK", fill=(120, 90, 80), font=font,
                                     anchor="mm")
            return img
    else:
        import diffusers
        import torch
        from diffusers import AutoPipelineForText2Image

        device = "cuda" if torch.cuda.is_available() else "cpu"
        dtype = torch.float16 if device == "cuda" else torch.float32
        pipe = AutoPipelineForText2Image.from_pretrained(args.model, revision=args.revision,
                                                         torch_dtype=dtype).to(device)
        pipe.set_progress_bar_config(disable=True)
        versions = {"torch_version": torch.__version__, "diffusers_version": diffusers.__version__}

        def generate(prompt, seed):
            gen = torch.Generator(device=device).manual_seed(seed)
            return pipe(prompt=prompt, num_inference_steps=args.steps, guidance_scale=0.0,
                        width=args.size, height=args.size, generator=gen).images[0]

    model = "mock-placeholder" if MOCK else args.model
    with open(out_dir / "visuals.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for j in jobs:
            t0 = time.perf_counter()
            image = generate(j["prompt"], j["seed"])
            secs = round(time.perf_counter() - t0, 3)
            meta = {"model": model, "revision": args.revision or "", "seed": j["seed"], "steps": args.steps,
                    "prompt": j["prompt"], "source_run_id": run_id, "case_id": j["case_id"]}
            label(image, meta, out_dir / j["file"])
            rel = (out_dir / j["file"]).relative_to(ROOT).as_posix()
            w.writerow({"source_run_id": run_id, **{k: j[k] for k in FIELDS if k in j}, "steps": args.steps,
                        "model": model, "revision": args.revision or "", **versions, "seconds": secs,
                        "image": rel, "skin_tone_observed_manual": "", "skin_tone_ok_manual": "", "quality_note": ""})
            f.flush()
            print(f"{j['file']:14s} {j['fitzpatrick_target']:3s} {secs:.2f}s")
    note = " MOCK placeholders: never results." if MOCK else ""
    print(f"{len(jobs)} visuals in {out_dir}. Check the skin tone of each image in visuals.csv.{note}")


if __name__ == "__main__":
    main()
