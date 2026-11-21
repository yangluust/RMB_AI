"""Finish a documented verification/metadata repair without refitting saved models."""
from pathlib import Path
import sys,json,hashlib,datetime
P=Path(__file__).resolve().parents[2]
M=P/'Consensus Coefficient c - Time Variation and Structural Breaks/Plotting 12-month Rolling c '
sys.path.insert(0,str(M/'code'))
from rolling_runtime import read,csv,sha,recipe_ids,save
from run_rolling import make_codebook
meta=json.loads((M/'output/run_metadata.json').read_text())
for name,want in meta['numerical_output_sha256'].items():assert sha(M/'output'/name)==want,name
before=meta['code_sha256'];after=recipe_ids();changed=[name for name in after if before.get(name)!=after[name]]
assert set(changed)<={'code/run_rolling.py','code/verify_rolling.py'},changed
csv(make_codebook(read(M/'output/rolling_c.csv')),M/'output/codebook.csv')
result=json.loads((M/'output/results.json').read_text());result.update(uses_future_observations=True,includes_anchor_day=True,complete_window_rule='[t-6 natural months,t+6 natural months), within declared source coverage')
save(M/'output/results.json',result)
meta['code_sha256']=after
for name in ['codebook.csv','results.json']:meta['numerical_output_sha256'][name]=sha(M/'output'/name)
meta['post_estimation_updates']=[{'purpose':'Correct residual past-only assertion in independent verifier; update generated codebook/status descriptions and centered-window metadata. No fitted coefficient/covariance/window membership changed.','changed_code':{n:{'before_sha256':before.get(n),'after_sha256':after[n]} for n in changed},'command':[sys.executable,'-B',str(__file__)],'script_sha256':sha(__file__),'at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()}]
save(M/'output/run_metadata.json',meta)
print(json.dumps({'verification_recipe_repaired':changed,'estimation_refitted':False}))
