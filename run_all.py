"""Rebuild the offline work sample. No external credentials are needed."""
from pathlib import Path
import subprocess,sys,os
ROOT=Path(__file__).resolve().parent
def launch(*parts,save=None):
    env={k:v for k,v in os.environ.items() if k not in ('GITHUB_TOKEN','CLAY_WEBHOOK_URL','CLAY_WEBHOOK_TOKEN','APOLLO_API_KEY','OPENAI_API_KEY','BRAVE_SEARCH_API_KEY')}
    print('Running',*parts,flush=True)
    result=subprocess.run([sys.executable,'-B',*parts],cwd=ROOT,env=env,capture_output=True,encoding='utf8')
    if save:(ROOT/'demo'/save).write_text(result.stdout+result.stderr,encoding='utf8')
    if result.returncode:
        raise RuntimeError(result.stdout+result.stderr)
    if save=='test_results.txt':print(result.stderr[-95:])
if __name__=='__main__':
    launch('-m','unittest','discover','-s','tests','-v',save='test_results.txt')
    launch('benchmark.py')
    launch('-m','studio.contracts')
    launch('-m','studio.acceptance')
    launch('-m','studio.supply','--csv','data/example_intake.csv','--csv-only','--out','demo/intake_example')
    launch('-m','studio.stress')
    launch('run.py','simulate','--seed','41','--rounds','8','--size','60','--test-size','240','--out','demo')
    launch('rehearsal.py')
    launch('run.py','sandbox',save='sandbox.txt')
    print('Ready. Open demo/Studio_Scout_Lab.html')
