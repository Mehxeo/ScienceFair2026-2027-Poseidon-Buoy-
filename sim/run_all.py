"""One command reproduces every number and figure.  python3 run_all.py [--quick]
--quick: verification only (~5 min). Full run ~1 h on 2 CPU cores (Colab high-RAM CPU is fine).
Each step writes to results/ and stops the pipeline if it fails."""
import subprocess, sys, time
steps = [["tests.py"], ["tests_ocean.py"], ["validate_rig.py", "--selftest"], ["field_analysis.py", "--selftest"], ["tests_switching.py"], ["tests_params.py"], ["uncertainty.py", "--selftest"]]
if "--quick" not in sys.argv:
    steps += [["ocean_campaign.py"], ["freq_response.py"], ["ocean_figures.py"], ["export_vis.py"], ["rig_replay.py"], ["buoy_design.py"], ["switching_campaign.py"], ["export_results.py"], ["science_review.py"], ["export_results.py"]]
for s in steps:
    t0 = time.time(); print(f"\n=== {' '.join(s)} ===", flush=True)
    r = subprocess.run([sys.executable] + s, capture_output=True, text=True)
    out = "\n".join(l for l in r.stdout.splitlines() if "warn" not in l.lower())
    print(out[-4000:])
    if r.returncode != 0 or "[FAIL]" in r.stdout:
        print(r.stderr[-3000:]); sys.exit(f"STOPPED: {' '.join(s)} failed")
    print(f"({time.time()-t0:.0f}s)")
print("\nAll steps passed. Results in results/.")
