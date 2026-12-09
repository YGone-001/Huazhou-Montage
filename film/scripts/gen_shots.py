#!/usr/bin/env python3
"""Turn data/shotlist.json into per-shot image prompts, and optionally generate them
with ANY image model through a pluggable adapter.

This skill is provider-agnostic: it never calls an image API itself. Three ways to use it:

1. Export prompts only (default) and generate the stills with whatever tool you have:

     python3 scripts/gen_shots.py                # writes out/prompts.json + out/prompts.md
     python3 scripts/gen_shots.py --print        # also prints them

   Save each result as  public/shots_raw/<id>.<png|jpg|jpeg|webp>
   (extra takes as <id>__v2.png, <id>__v3.png ...; registration uses the plain <id> file).

2. Python adapter: a file that defines

     def generate(prompt: str, size: str, out_path: str, *, aspect: str,
                  ref: str | None = None, refnote: str | None = None, shot: dict) -> str | None

   It must write ONE image to out_path (or return the path it actually wrote, e.g. with a
   different extension). Raise an exception on failure. See scripts/adapters/example_adapter.py.

     python3 scripts/gen_shots.py --adapter scripts/adapters/my_adapter.py --jobs 2

3. Shell command template (any CLI): placeholders {prompt_file} {prompt} {size} {aspect}
   {out} {id} {ref} are filled per shot ({prompt} is shell-quoted).

     python3 scripts/gen_shots.py --cmd 'mytool gen --prompt-file {prompt_file} --size {size} -o {out}'

Already-present shots are skipped, so reruns only fill gaps; --force regenerates.
Pass shot ids to limit the run:  python3 scripts/gen_shots.py s01_honey s05_leaf --force
"""
import argparse, importlib.util, json, shlex, subprocess, sys, time, traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "public" / "shots_raw"
OUT = ROOT / "out"
LOG = ROOT / "data" / "gen_log.jsonl"
EXTS = (".png", ".jpg", ".jpeg", ".webp")


def build_prompt(spec, shot):
    fields = {**spec["defaults"], **shot}
    return spec["template"].format(**fields)


def default_size(spec):
    """Pixel size for the stills: shotlist "size" wins, else film.config width x height."""
    if spec.get("size"):
        return spec["size"]
    cfg = json.loads((ROOT / "data" / "film.config.json").read_text(encoding="utf-8"))
    return f'{cfg["width"]}x{cfg["height"]}'


def existing(shot_id):
    return [p for p in RAW.glob(f"{shot_id}.*") if p.suffix.lower() in EXTS]


def manifest(spec, shots):
    size, aspect = default_size(spec), spec.get("aspect", "16:9")
    items = []
    for s in shots:
        if s.get("role") in ("open", "end") or s.get("mediaType") == "procedural":
            continue
        it = {"id": s["id"], "act": s.get("act"), "aspect": s.get("aspect", aspect),
              "size": s.get("size", size), "out": f"public/shots_raw/{s['id']}.png",
              "prompt": build_prompt(spec, s)}
        if s.get("ref"):
            it["ref"], it["refnote"] = s["ref"], s.get("refnote", "")
        items.append(it)
    return items


def write_manifest(items):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "prompts.json").write_text(json.dumps(items, indent=1, ensure_ascii=False), encoding="utf-8")
    md = ["# Shot prompts", "",
          "Generate each still with any image model at the given aspect/size, no text or "
          "watermark, and save it to the `out` path (png/jpg/webp all work).", ""]
    for it in items:
        md += [f"## {it['id']}  ({it['act']}, {it['aspect']}, {it['size']})",
               f"save as: `{it['out']}`"]
        if it.get("ref"):
            md.append(f"reference image: `{it['ref']}` ({it['refnote']})")
        md += ["", "```", it["prompt"], "```", ""]
    (OUT / "prompts.md").write_text("\n".join(md), encoding="utf-8")


def load_adapter(path):
    spec = importlib.util.spec_from_file_location("shot_adapter", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if not hasattr(mod, "generate"):
        sys.exit(f"{path} must define generate(prompt, size, out_path, ...)")
    return mod.generate


def run_one(item, shot, args, gen):
    out = ROOT / item["out"]
    t0, rec = time.time(), {"id": item["id"], "ok": False}
    for attempt in range(args.retries + 1):
        try:
            if gen:
                got = gen(item["prompt"], item["size"], str(out), aspect=item["aspect"],
                          ref=item.get("ref"), refnote=item.get("refnote"), shot=shot)
            else:
                pf = OUT / "prompts" / f"{item['id']}.txt"
                pf.parent.mkdir(parents=True, exist_ok=True)
                pf.write_text(item["prompt"], encoding="utf-8")
                cmd = args.cmd.format(prompt_file=shlex.quote(str(pf)), prompt=shlex.quote(item["prompt"]),
                                      size=item["size"], aspect=item["aspect"], out=shlex.quote(str(out)),
                                      id=item["id"], ref=shlex.quote(item.get("ref") or ""))
                subprocess.run(cmd, shell=True, check=True, timeout=args.timeout)
                got = None
            files = [Path(got)] if got else existing(item["id"])
            if files and files[0].exists():
                rec.update(ok=True, file=str(files[0]))
                break
            rec["err"] = "adapter returned but no image was written"
        except Exception as e:  # keep going with the other shots
            rec["err"] = "".join(traceback.format_exception_only(type(e), e)).strip()[-500:]
        if attempt < args.retries:
            time.sleep(min(60, 5 * (attempt + 1)))
    rec["seconds"] = round(time.time() - t0, 1)
    with LOG.open("a") as fh:
        fh.write(json.dumps(rec) + "\n")
    print(("OK  " if rec["ok"] else "ERR ") + item["id"], rec.get("err", ""), flush=True)
    return rec


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--print", action="store_true", help="print prompts to stdout")
    ap.add_argument("--adapter", help="python file defining generate(prompt, size, out_path, ...)")
    ap.add_argument("--cmd", help="shell command template, see docstring")
    ap.add_argument("--jobs", type=int, default=2, help="parallel generations (respect your provider's limits)")
    ap.add_argument("--retries", type=int, default=2)
    ap.add_argument("--timeout", type=int, default=900, help="seconds per --cmd call")
    ap.add_argument("--force", action="store_true", help="regenerate shots that already exist")
    args = ap.parse_args()

    spec = json.loads((ROOT / "data" / "shotlist.json").read_text(encoding="utf-8"))
    shots = [s for s in spec["shots"] if not args.ids or s["id"] in args.ids]
    items = manifest(spec, shots)
    write_manifest(manifest(spec, spec["shots"]))
    if args.print:
        for it in items:
            print(it["id"], f"[{it['aspect']}, {it['size']}] ->", it["out"], "\n ", it["prompt"], "\n")
    RAW.mkdir(parents=True, exist_ok=True)
    missing = [it["id"] for it in items if not existing(it["id"])]
    if not (args.adapter or args.cmd):
        print(f"wrote {OUT / 'prompts.json'} and {OUT / 'prompts.md'} (all {len(spec['shots'])} shots)")
        print(f"missing in public/shots_raw/: {len(missing)}" + (f" -> {' '.join(missing)}" if missing else ""))
        print("Generate them with any image model (or pass --adapter / --cmd), then run register_horizons.py.")
        return
    gen = load_adapter(args.adapter) if args.adapter else None
    by_id = {s["id"]: s for s in shots}
    todo = [it for it in items if args.force or not existing(it["id"])]
    print(f"{len(todo)} shot(s) to generate, {args.jobs} at a time")
    with ThreadPoolExecutor(max_workers=args.jobs) as ex:
        results = list(ex.map(lambda it: run_one(it, by_id[it["id"]], args, gen), todo))
    bad = [r["id"] for r in results if not r["ok"]]
    print("failed:", bad if bad else "none")


if __name__ == "__main__":
    main()
