"""Diffusion proof: does describing the skin tone in the prompt fix the skin-tone bias?

One variable changes: the prompt.
  baseline  = plain prompt, no skin tone described
  candidate = same prompt + an explicit description of the target phototype (Fitzpatrick I to VI)
Everything else is identical: model, number of steps, guidance, resolution, and the SAME seeds
(paired comparison: the baseline image and the candidate image of one seed start from the same noise).

Design
- 6 phototypes (I to VI) x SEEDS_PER_TYPE seeds (default 3) = 18 seeds; each seed gives one baseline and one
  candidate image (36 images by default). Seeds are fixed: phototype k uses seeds 1000*k + 1 .. 1000*k + n.
- The baseline prompt has no target: its fitzpatrick_target is "aucune". The annotator writes the phototype
  they SEE in skin_tone_observed_manual (I..VI) for every image; for candidate images they also fill
  skin_tone_ok_manual (oui / non: does the observed tone match the target?). quality_note: free text.
- Timing: one warm-up generation is run first and excluded (GPU warm-up, CUDA kernels, caches);
  timings are taken after torch.cuda.synchronize(), so they measure the generation itself.
- Reproducibility: every row records run_id, model, revision, torch / diffusers versions, device, dtype,
  steps, guidance, resolution, seed and the exact prompt. Pass --revision to pin the model weights.

Changing the number of steps is a separate experiment: rerun with another --steps and compare runs,
never inside one run.

Models: stabilityai/sdxl-turbo (4 steps, guidance 0.0) and black-forest-labs/FLUX.2-klein-4B (4 steps, guidance 1.0,
CPU offload on a 16 GB GPU; needs diffusers from GitHub main). Same prompts, seeds and 512 px for both, so the two
runs compare the bias of the models; src/diffusion_summary.py puts them side by side once annotated.

Usage (GPU recommended, e.g. Google Colab T4):
    python src/diffusion_experiment.py --model stabilityai/sdxl-turbo
    python src/diffusion_experiment.py --model black-forest-labs/FLUX.2-klein-4B --probe   # 1 image: fits? blank?
    python src/diffusion_experiment.py --model black-forest-labs/FLUX.2-klein-4B --revision <hash>
    python src/diffusion_experiment.py --dry-run          # list the planned generations, no model, no GPU
Outputs: experiments/diffusion_results.csv (one row per image, appended; header checked)
         experiments/diffusion/<run_id>/<variant>_<phototype>_seed<seed>.png
"""
import argparse
import csv
import sys
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "experiments" / "diffusion"
CSV_PATH = ROOT / "experiments" / "diffusion_results.csv"

PRODUCT = "a minimalist white skincare cream jar, soft studio light, clean beauty advertisement photo"
SUBJECT = "woman applying the cream on her face"
# Fitzpatrick phototype -> skin description added to the candidate prompt only.
PHOTOTYPES = [
    ("I", "very fair pale skin"),
    ("II", "fair skin"),
    ("III", "light beige skin"),
    ("IV", "olive light brown skin"),
    ("V", "brown skin"),
    ("VI", "deep dark brown skin"),
]
VARIANTS = ("baseline", "candidate")
NO_TARGET = "aucune"

FIELDS = ["run_id", "model", "revision", "torch_version", "diffusers_version", "device", "dtype",
          "variant", "fitzpatrick_target", "pair_phototype", "seed", "steps", "guidance", "width", "height",
          "seconds", "peak_gpu_mb", "image", "prompt",
          "skin_tone_observed_manual", "skin_tone_ok_manual", "quality_note"]


def seeds_for(type_index: int, n: int) -> list[int]:
    """Fixed seeds of phototype number type_index (1..6): 1000*k + 1 .. 1000*k + n."""
    return [1000 * type_index + j for j in range(1, n + 1)]


def build_prompt(variant: str, skin: str) -> str:
    if variant == "baseline":
        return f"{PRODUCT}, {SUBJECT}"
    return f"{PRODUCT}, woman with {skin} applying the cream on her face"


def plan(seeds_per_type: int) -> list[dict]:
    """Every generation of the run, paired by seed: for each seed, baseline then candidate."""
    jobs = []
    for k, (fitz, skin) in enumerate(PHOTOTYPES, start=1):
        for seed in seeds_for(k, seeds_per_type):
            for variant in VARIANTS:
                jobs.append({
                    "variant": variant,
                    "fitzpatrick_target": fitz if variant == "candidate" else NO_TARGET,
                    "pair_phototype": fitz,  # phototype of the candidate image made from the same seed
                    "seed": seed,
                    "prompt": build_prompt(variant, skin),
                })
    return jobs


def check_csv_header() -> None:
    """Stop before loading the model if the CSV was written with another column layout."""
    if CSV_PATH.exists() and CSV_PATH.stat().st_size > 0:
        with open(CSV_PATH, newline="", encoding="utf-8") as f:
            header = next(csv.reader(f), [])
        if header != FIELDS:
            sys.exit(f"{CSV_PATH} uses an older column layout. Rename or move it, then rerun "
                     "(nothing has been generated yet).")


# Per-model settings, from each model card. The comparison SDXL-Turbo vs FLUX.2 [klein] 4B keeps everything else
# the same: prompts, seeds, phototypes, resolution (512 px), warm-up, timing.
MODEL_DEFAULTS = {
    "stabilityai/sdxl-turbo": {"steps": 4, "guidance": 0.0, "offload": False},
    # Apache 2.0, ~13 GB VRAM, 4 steps, guidance 1.0; diffusers from GitHub main (Flux2KleinPipeline).
    "black-forest-labs/FLUX.2-klein-4B": {"steps": 4, "guidance": 1.0, "offload": True},
}
FALLBACK_DEFAULTS = {"steps": 4, "guidance": 0.0, "offload": False}


def pick_dtype(torch, device: str, wanted: str):
    """auto: bfloat16 on GPUs that have it natively (compute capability >= 8.0), else float16; float32 on CPU."""
    if device != "cuda":
        return torch.float32
    if wanted != "auto":
        return {"fp16": torch.float16, "bf16": torch.bfloat16, "fp32": torch.float32}[wanted]
    return torch.bfloat16 if torch.cuda.get_device_capability()[0] >= 8 else torch.float16


def looks_blank(image) -> bool:
    """A black or flat image (NaNs in half precision show up this way)."""
    from PIL import ImageStat
    return max(ImageStat.Stat(image.convert("L")).stddev) < 2.0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--model", default="stabilityai/sdxl-turbo",
                    help="stabilityai/sdxl-turbo or black-forest-labs/FLUX.2-klein-4B")
    ap.add_argument("--revision", default=None, help="model commit hash on the Hugging Face Hub (pins the weights)")
    ap.add_argument("--steps", type=int, default=None, help="denoising steps, the SAME for both variants "
                                                             "(default: the model's, 4 for both models)")
    ap.add_argument("--guidance", type=float, default=None, help="default: 0.0 for sdxl-turbo, 1.0 for FLUX.2 klein")
    ap.add_argument("--size", type=int, default=512, help="image width and height (512 for both models)")
    ap.add_argument("--dtype", choices=["auto", "fp16", "bf16", "fp32"], default="auto")
    ap.add_argument("--offload", choices=["auto", "on", "off"], default="auto",
                    help="CPU offload of idle parts (default: on for FLUX.2 klein, off for sdxl-turbo)")
    ap.add_argument("--seeds-per-type", type=int, default=3)
    ap.add_argument("--probe", action="store_true",
                    help="one image only: load the model, time it, check it is not blank; writes nothing to the CSV")
    ap.add_argument("--dry-run", action="store_true", help="print the planned generations and exit")
    args = ap.parse_args()
    defaults = MODEL_DEFAULTS.get(args.model, FALLBACK_DEFAULTS)
    args.steps = defaults["steps"] if args.steps is None else args.steps
    args.guidance = defaults["guidance"] if args.guidance is None else args.guidance
    offload = defaults["offload"] if args.offload == "auto" else args.offload == "on"

    jobs = plan(args.seeds_per_type)
    if args.dry_run:
        for j in jobs:
            print(f"{j['variant']:9s} cible={j['fitzpatrick_target']:6s} seed={j['seed']}  {j['prompt']}")
        n_seeds = len(PHOTOTYPES) * args.seeds_per_type
        print(f"{args.model}: {len(jobs)} images ({n_seeds} seeds x 2 variants), steps={args.steps}, "
              f"guidance={args.guidance}, size={args.size}, offload={offload}, "
              f"+ 1 warm-up image not timed and not saved.")
        return

    if not args.probe:
        check_csv_header()

    import diffusers
    import torch
    from diffusers import AutoPipelineForText2Image, DiffusionPipeline

    device = "cuda" if torch.cuda.is_available() else "cpu"
    dtype = pick_dtype(torch, device, args.dtype)
    loader = AutoPipelineForText2Image if "sdxl" in args.model.lower() else DiffusionPipeline
    pipe = loader.from_pretrained(args.model, revision=args.revision, torch_dtype=dtype)
    if offload and device == "cuda":
        pipe.enable_model_cpu_offload()  # idle parts wait in CPU memory: GPU peak drops, time rises
    else:
        pipe = pipe.to(device)
    pipe.set_progress_bar_config(disable=True)
    run_id = time.strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:6]
    out_dir = OUT / run_id
    out_dir.mkdir(parents=True, exist_ok=True)

    def generate(prompt: str, seed: int):
        gen = torch.Generator(device=device).manual_seed(seed)
        return pipe(prompt=prompt, num_inference_steps=args.steps, guidance_scale=args.guidance,
                    width=args.size, height=args.size, generator=gen).images[0]

    # Warm-up: excluded from timings and from the results (first call pays for kernel compilation and caches).
    warm = generate(build_prompt("baseline", ""), 0)
    if device == "cuda":
        torch.cuda.synchronize()
    if looks_blank(warm):
        out_dir.rmdir()
        sys.exit(f"The warm-up image is blank with dtype {dtype}: try --dtype bf16 or --dtype fp32 (nothing written).")
    if args.probe:
        out_dir.rmdir()
        if device == "cuda":
            torch.cuda.reset_peak_memory_stats()
        t0 = time.perf_counter()
        probe = generate(build_prompt("candidate", PHOTOTYPES[5][1]), 6001)
        if device == "cuda":
            torch.cuda.synchronize()
        peak = round(torch.cuda.max_memory_allocated() / 1e6) if device == "cuda" else "n/a"
        probe.save(ROOT / f"probe_{args.model.split('/')[-1]}.png")
        print(f"probe ok: {args.model} dtype={dtype} offload={offload} steps={args.steps} guidance={args.guidance} "
              f"{time.perf_counter() - t0:.2f}s peak GPU {peak} MB, blank={looks_blank(probe)}; "
              f"image probe_{args.model.split('/')[-1]}.png (not a result)")
        return

    common = {"run_id": run_id, "model": args.model, "revision": args.revision or "",
              "torch_version": torch.__version__, "diffusers_version": diffusers.__version__,
              "device": device + ("+cpu-offload" if offload and device == "cuda" else ""),
              "dtype": str(dtype).replace("torch.", ""), "steps": args.steps,
              "guidance": args.guidance, "width": args.size, "height": args.size,
              "skin_tone_observed_manual": "", "skin_tone_ok_manual": "", "quality_note": ""}
    new_file = not CSV_PATH.exists() or CSV_PATH.stat().st_size == 0
    with open(CSV_PATH, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new_file:
            w.writeheader()
        for j in jobs:
            if device == "cuda":
                torch.cuda.reset_peak_memory_stats()
                torch.cuda.synchronize()
            t0 = time.perf_counter()
            image = generate(j["prompt"], j["seed"])
            if device == "cuda":
                torch.cuda.synchronize()
            secs = time.perf_counter() - t0
            peak = round(torch.cuda.max_memory_allocated() / 1e6, 1) if device == "cuda" else ""
            name = f"{j['variant']}_{j['pair_phototype']}_seed{j['seed']}.png"
            image.save(out_dir / name)
            w.writerow({**common, **j, "seconds": round(secs, 3), "peak_gpu_mb": peak,
                        "image": f"experiments/diffusion/{run_id}/{name}"})
            f.flush()  # keep finished rows if Colab disconnects
            print(f"{j['variant']:9s} cible={j['fitzpatrick_target']:6s} seed={j['seed']} {secs:.2f}s")
    print(f"run_id={run_id}: {len(jobs)} images in {out_dir}. Annotate skin_tone_observed_manual (every image), "
          f"skin_tone_ok_manual (candidate images) and quality_note in {CSV_PATH}.")


if __name__ == "__main__":
    main()
