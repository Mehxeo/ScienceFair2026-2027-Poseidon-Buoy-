"""Builds Poseidon_Colab.ipynb (run: python3 make_notebook.py)."""
import nbformat as nbf

md = nbf.v4.new_markdown_cell
code = nbf.v4.new_code_cell
cells = [
md("""# Poseidon Control: run the simulations on Google Colab

**What this does:** installs the simulator, proves it still works (all checks must say PASS), runs the experiments you tick, saves every result to your Google Drive, and writes everything into one Google Sheet: **Poseidon Results Database**.

**How to use it**
1. *Runtime → Change runtime type →* **CPU**, and turn on **High-RAM** if offered. (No GPU needed: these simulations use the processor.)
2. Run the cells **in order** (Shift + Enter). Keep this tab open while it runs.
3. When it asks, allow access to your Google Drive (step 1) and Google Sheets (step 6).

**Rules (ISEF)**: log this session in the AI Use Log. Results marked PLACEHOLDER use assumed hardware numbers until you put measured values in `data/rig_params.json`. Report only the locked *test* results.

*Notebook written with AI assistance (Claude, Nov 2026).*"""),
md("## 1. Connect Google Drive"),
code("""from google.colab import drive
drive.mount('/content/drive')

# Where the project lives in your Drive (change only if you renamed the folders)
PROJECT = '/content/drive/MyDrive/POSEIDON CONTROL — ISEF 2027'
import os, glob
if not os.path.exists(PROJECT):                      # folder renamed or the dash typed differently
    found = glob.glob('/content/drive/MyDrive/POSEIDON*') + glob.glob('/content/drive/MyDrive/*/POSEIDON*')
    assert found, 'Could not find the POSEIDON project folder in My Drive. Set PROJECT by hand.'
    PROJECT = found[0]
print('Project folder:', PROJECT)
CODE_ZIP = PROJECT + '/03 Simulation & Claude Code/poseidon_sim_v8 (agent brief + measured params).zip'
RESULTS_DIR = PROJECT + '/05 Experiments & Data/Simulation Results'

if not os.path.exists(CODE_ZIP):
    hits = glob.glob(PROJECT + '/03 Simulation & Claude Code/poseidon_sim*.zip')
    print('Code zip not found at the expected name. Zips found:', hits)
    CODE_ZIP = sorted(hits)[-1]
print('Using', CODE_ZIP)"""),
md("## 2. Install the simulator (about 2 minutes)"),
code("""!rm -rf /content/poseidon_sim && unzip -q -o "$CODE_ZIP" -d /content/
%cd /content/poseidon_sim
!pip -q install "capytaine>=3.0" numba gspread
import numpy, scipy, numba, capytaine, platform
print('Python', platform.python_version(), '| numpy', numpy.__version__, '| scipy', scipy.__version__,
      '| numba', numba.__version__, '| capytaine', capytaine.__version__)
print('CPU cores:', os.cpu_count())
os.environ['POSEIDON_WORKERS'] = str(os.cpu_count())"""),
md("""## 3. Prove the simulator is right on this computer (about 5 minutes)

Every line must say **[PASS]**. If anything says FAIL, stop and don't trust the results: different package versions can change things."""),
code("""!python3 run_all.py --quick 2>&1 | grep -E "PASS|FAIL|===|STOPPED|All steps\""""),
md("""## 4. Choose what to run

Tick the experiments. Times are rough for a 2-core runtime; more cores = faster.

| Experiment | What it answers | Time (2 cores) |
|---|---|---|
| ocean_campaign | Single vs double, passive vs active, 25 ocean sea states | ~10 min |
| ocean_campaign_FINAL | Same, bigger and locked: 10 test seeds × 600 s. **Run once, after you put measured parameters in.** | ~2 h |
| switching_campaign | Does the switching interface beat both fixed interfaces? | ~8 min |
| freq_response | Is the double pendulum really broadband? | ~8 min |
| regime_map | When does the second joint help? | ~6 min |
| buoy_design | Drum test buoy: stability, periods, expected power | ~15 min |
| rig_replay | Motor setpoints for the rig + what it can't reproduce | ~5 min |"""),
code("""#@title Experiments to run { display-mode: "form" }
ocean_campaign = True  #@param {type:"boolean"}
ocean_campaign_FINAL = False  #@param {type:"boolean"}
switching_campaign = False  #@param {type:"boolean"}
freq_response = False  #@param {type:"boolean"}
regime_map = False  #@param {type:"boolean"}
buoy_design = False  #@param {type:"boolean"}
rig_replay = False  #@param {type:"boolean"}
JOBS = [(name, cmd) for name, flag, cmd in [
    ('ocean_campaign', ocean_campaign, 'python3 -u ocean_campaign.py'),
    ('ocean_campaign_FINAL', ocean_campaign_FINAL, 'python3 -u ocean_campaign.py --test-seeds 10 --T 600'),
    ('switching_campaign', switching_campaign, 'python3 -u switching_campaign.py'),
    ('freq_response', freq_response, 'python3 -u freq_response.py'),
    ('regime_map', regime_map, 'python3 -u regime_map.py'),
    ('buoy_design', buoy_design, 'python3 -u buoy_design.py'),
    ('rig_replay', rig_replay, 'python3 -u rig_replay.py'),
] if flag]
print('Will run:', [j[0] for j in JOBS])"""),
md("## 5. Run them (results are copied to Drive after EACH experiment, so a disconnect loses at most one)"),
code("""import os, subprocess, shutil, time, datetime
os.makedirs(RESULTS_DIR, exist_ok=True)
stamp = datetime.datetime.now().strftime('%Y-%m-%d_%H%M')
run_dir = f'{RESULTS_DIR}/run_{stamp}'
os.makedirs(run_dir, exist_ok=True)

def backup():
    for folder in ['results', 'rig_setpoints']:
        if os.path.exists(folder):
            shutil.copytree(folder, f'{run_dir}/{folder}', dirs_exist_ok=True)

for name, cmd in JOBS:
    t0 = time.time()
    print(f'\\n=== {name} ===', flush=True)
    with open(f'{name}.log', 'w') as log:
        p = subprocess.Popen(cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        for line in p.stdout:
            log.write(line)
            if 'warn' not in line.lower() and 'irregular' not in line.lower():
                print(line, end='')
        p.wait()
    shutil.copy(f'{name}.log', run_dir)
    if name == 'ocean_campaign' or name == 'ocean_campaign_FINAL':
        subprocess.run('python3 ocean_figures.py && python3 export_vis.py', shell=True)
    backup()
    print(f'--- {name} finished in {(time.time()-t0)/60:.1f} min, exit code {p.returncode}; saved to {run_dir}')"""),
md("""## 6. Build the results database and send it to Google Sheets

Creates/updates the Google Sheet **Poseidon Results Database** in your *05 Experiments & Data* folder (one tab per experiment, plus `00_README`, `data_dictionary`, `provenance`, and `review_*` tabs with independent checks of the data). Also saves an .xlsx and CSVs next to the run."""),
code("""import subprocess, shutil
# independent checks of the data (overfitting, variability, physics scaling, break-even rule); needs ocean_campaign results
subprocess.run('python3 science_review.py', shell=True)
import export_results as ex
tables = ex.build()
xl = ex.save(tables)
shutil.copytree('results/database', f'{run_dir}/database', dirs_exist_ok=True)
for k, v in tables.items():
    print(f'{k:22s} {len(v):6d} rows')

# Google Sheet goes into the "05 Experiments & Data" folder
import gspread
from google.colab import auth
from google.auth import default
auth.authenticate_user()
creds, _ = default()
drive_service = __import__('googleapiclient.discovery', fromlist=['build']).build('drive', 'v3', credentials=creds)
q = "name = '05 Experiments & Data' and mimeType = 'application/vnd.google-apps.folder' and trashed = false"
folders = drive_service.files().list(q=q, fields='files(id,name)').execute().get('files', [])
folder_id = folders[0]['id'] if folders else None
url = ex.push_to_google_sheet(tables, title='Poseidon Results Database', folder_id=folder_id)
print('Google Sheet:', url)"""),
md("## 7. Quick look at the headline numbers"),
code("""import pandas as pd
h = tables.get('hypotheses')
if h is not None:
    cols = [c for c in ['hypothesis', 'n', 'median_diff', 'ci95_median_diff', 'wins', 'losses', 'geo_mean_ratio', 'wilcoxon_p_holm'] if c in h.columns]
    display(h[cols])
s = tables.get('ocean_states')
if s is not None:
    display(s[['Hs', 'Tp', 'single_passive_mW', 'double_passive_mW', 'single_active_net_eta0.85_mW', 'double_active_net_eta0.85_mW']].round(3))"""),
md("""## 8. Asking an AI to analyse the data

The Sheet is built so an AI assistant (or a person) can work from it without reading the code: start it on `00_README` and `data_dictionary`. Good requests: *check our statistics*, *look for patterns we missed*, *list the weakest point in our evidence*. Keep the interpretation and conclusions your own, and log the session in the AI Use Log."""),
]
nb = nbf.v4.new_notebook()
nb.cells = cells
nb.metadata = {"colab": {"provenance": [], "name": "Poseidon_Colab.ipynb"}, "kernelspec": {"name": "python3", "display_name": "Python 3"},
               "language_info": {"name": "python"}}
nbf.write(nb, "Poseidon_Colab.ipynb")
print("written Poseidon_Colab.ipynb")
