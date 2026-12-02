"""
One command for a complete, documented simulation campaign.

  python3 run_plan.py --stage pilot     # current sizes (~1 h on 2 cores): rehearsal on placeholder numbers
  python3 run_plan.py --stage final     # the real campaign (~100k runs, ~14 CPU-hours; ~2 h on 8 cores)
  python3 run_plan.py --stage smoke     # tiny sizes, checks the pipeline end to end (~10 min)

What it always does, in order (AGENT_BRIEF section 3):
  1. refuses 'final' while hardware numbers are placeholders (override: --allow-placeholder, and the
     outputs are then labelled PLACEHOLDER everywhere)
  2. runs all verification checks; stops on any failure
  3. archives current results to results_archive/<time>_<stage>/ (nothing is ever overwritten unarchived)
  4. runs each experiment with the sizes in PLANS (justified in FINAL_RUN_PLAN.md)
  5. checks each experiment's output exists and is new
  6. runs the independent data review and rebuilds the results database
  7. writes results/run_manifest_<stage>.json (versions, cores, commands, durations, exit codes)
"""
import argparse, datetime as dt, json, os, platform, shutil, subprocess, sys, time

PLANS = {
    "smoke": [
        ("ocean_campaign", "ocean_campaign.py --dev-seeds 1 --test-seeds 1 --T 20", ["results/ocean_pilot.json"]),
        ("switching_campaign", "switching_campaign.py --dev-seeds 1 --test-seeds 1 --T 20", ["results/switching.json"]),
        ("uncertainty", "uncertainty.py --draws 2 --dev-seeds 1 --T 20", ["results/uncertainty.json"]),
    ],
    "pilot": [
        ("ocean_campaign", "ocean_campaign.py --dev-seeds 2 --test-seeds 3 --T 300", ["results/ocean_pilot.json"]),
        ("switching_campaign", "switching_campaign.py --dev-seeds 2 --test-seeds 3 --T 300", ["results/switching.json"]),
        ("freq_response", "freq_response.py", ["results/freq_response.json"]),
        ("regime_map", "regime_map.py --seeds 6", ["results/regime_map.json"]),
        ("buoy_design", "buoy_design.py --seeds 2", ["results/buoy_design.json"]),
        ("uncertainty", "uncertainty.py --draws 50 --dev-seeds 2 --T 300", ["results/uncertainty.json"]),
    ],
    "final": [
        ("ocean_campaign", "ocean_campaign.py --dev-seeds 5 --test-seeds 30 --T 600", ["results/ocean_pilot.json"]),
        ("switching_campaign", "switching_campaign.py --dev-seeds 5 --test-seeds 15 --T 600", ["results/switching.json"]),
        ("freq_response", "freq_response.py", ["results/freq_response.json"]),
        ("regime_map", "regime_map.py --seeds 30", ["results/regime_map.json"]),
        ("buoy_design", "buoy_design.py --seeds 8", ["results/buoy_design.json"]),
        ("uncertainty", "uncertainty.py --draws 200 --dev-seeds 2 --T 300", ["results/uncertainty.json"]),
    ],
}
AFTER = ["ocean_figures.py", "export_vis.py", "rig_replay.py", "export_results.py", "science_review.py", "export_results.py"]


def sh(cmd, log):
    t0 = time.time()
    with open(log, "w") as f:
        r = subprocess.run([sys.executable, "-u"] + cmd.split(), stdout=f, stderr=subprocess.STDOUT)
    return r.returncode, round(time.time() - t0, 1)


def versions():
    out = {"python": platform.python_version()}
    for m in ("numpy", "scipy", "numba", "capytaine", "matplotlib", "pandas"):
        try:
            out[m] = __import__(m).__version__
        except Exception as e:
            out[m] = f"missing ({e})"
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=list(PLANS), required=True)
    ap.add_argument("--allow-placeholder", action="store_true", help="run 'final' before hardware is measured (labelled PLACEHOLDER)")
    ap.add_argument("--skip-checks", action="store_true", help="only for 'smoke' when the checks just passed")
    a = ap.parse_args()
    from sim import param_source
    src = param_source()
    if a.stage == "final" and src.startswith("PLACEHOLDER") and not a.allow_placeholder:
        sys.exit("STOP: hardware numbers are still placeholders (no data/rig_params.json). Measure the rig first, "
                 "or rerun with --allow-placeholder to produce a clearly labelled PLACEHOLDER campaign.")
    stamp = dt.datetime.now().strftime("%Y-%m-%d_%H%M")
    os.makedirs("logs", exist_ok=True)
    man = dict(stage=a.stage, started=stamp, param_source=src, cores=os.cpu_count(),
               workers=os.environ.get("POSEIDON_WORKERS", str(os.cpu_count())), versions=versions(),
               code_version=open("VERSION").read().strip() if os.path.exists("VERSION") else "?", steps=[])
    if not a.skip_checks:
        print("== verification checks", flush=True)
        rc, sec = sh("run_all.py --quick", f"logs/{stamp}_checks.log")
        txt = open(f"logs/{stamp}_checks.log").read()
        man["steps"].append(dict(step="run_all.py --quick", exit=rc, seconds=sec, passes=txt.count("[PASS]"), fails=txt.count("[FAIL]")))
        if rc != 0 or "[FAIL]" in txt:
            json.dump(man, open(f"logs/{stamp}_manifest_FAILED.json", "w"), indent=1)
            sys.exit(f"STOP: a verification check failed; see logs/{stamp}_checks.log. No campaign was run.")
        print(f"   {txt.count('[PASS]')} checks passed ({sec:.0f} s)", flush=True)
    arch = f"results_archive/{stamp}_{a.stage}"
    for d in ("results", "rig_setpoints"):
        if os.path.exists(d):
            shutil.copytree(d, f"{arch}/{d}")
    print(f"== archived current results to {arch}", flush=True)
    for name, cmd, outputs in PLANS[a.stage]:
        print(f"== {name}: python3 {cmd}", flush=True)
        t_start = time.time()
        rc, sec = sh(cmd, f"logs/{stamp}_{name}.log")
        fresh = all(os.path.exists(o) and os.path.getmtime(o) >= t_start for o in outputs)
        man["steps"].append(dict(step=cmd, exit=rc, seconds=sec, outputs_fresh=fresh))
        print(f"   exit {rc}, {sec/60:.1f} min, outputs fresh: {fresh}", flush=True)
        if rc != 0 or not fresh:
            json.dump(man, open(f"logs/{stamp}_manifest_FAILED.json", "w"), indent=1)
            sys.exit(f"STOP: {name} failed (see logs/{stamp}_{name}.log). Earlier results are safe in {arch}.")
        json.dump(man, open(f"results/run_manifest_{a.stage}.json", "w"), indent=1)
    failed_after = []
    for s in AFTER:
        rc, sec = sh(s, f"logs/{stamp}_{s.replace('.py', '')}.log")
        man["steps"].append(dict(step=s, exit=rc, seconds=sec))
        print(f"== {s}: exit {rc}", flush=True)
        if rc != 0:
            failed_after.append(s)
    man["failed_after_steps"] = failed_after
    man["finished"] = dt.datetime.now().strftime("%Y-%m-%d_%H%M")
    json.dump(man, open(f"results/run_manifest_{a.stage}.json", "w"), indent=1)
    if failed_after:
        print(f"\nWARNING: these follow-up steps failed and their outputs are stale: {failed_after} (see logs/). The campaign results themselves are saved.")
    print(f"\nDone. Manifest: results/run_manifest_{a.stage}.json. Database: results/database/. "
          f"Previous results: {arch}. Next: compare with the archive (AGENT_BRIEF step 7) and write the session report.")
