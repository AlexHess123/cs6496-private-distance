"""Create a curated distribution; never recurse through private recordings/builds."""
import hashlib,json,zipfile,re
from pathlib import Path
root=Path(__file__).resolve().parent
patterns=['tests/*.py','zk/*.py','zk/*.mjs','zk/*.circom','zk/gps/*.py','zk/gps/*.mjs','zk/gps/*.circom','zk/gps/limits.json','samples/*.gpx','samples/downsampling/*.gpx','samples/public/*','results/2026-12-01/*.json','results/2026-12-01/*.csv','results/2026-12-02/*.json','results/2026-12-03/*.json','results/2026-12-03/*.csv','verifier_bundle_gps/*.json','verifier_bundle_gps/*.md','verifier_bundle_gps/authenticated-demo/*.json','verifier_bundle_gps/authenticated-demo/*.pem','verifier_bundle_gps/authenticated-2000-demo/*.json','verifier_bundle_gps/authenticated-2000-demo/*.pem']
explicit=['.gitignore','.gitattributes','README.md','REPRODUCE.md','WALK_REPRODUCTION.md','AI_ASSISTANCE.md','DESIGN.md','RECORDING_AUTHENTICATION.md','SETUP_CEREMONY.md','SUPPORT_2000_POINTS.md','package.json','package-lock.json','requirements-analysis.txt','distance.py','experiments.py','make_samples.py','summarize_results.py','summarize_2000.py','summarize_downsampling.py','summarize_walk.py','plot_results.py','plot_downsampling.py','package_source.py','paper/report-draft.tex','paper/IEEEtran.cls','paper/evaluation-generated.tex','paper/extension2000-generated.tex','paper/downsampling-generated.tex','paper/performance.pdf','paper/downsampling-performance.pdf','paper/CS6496-Workshop-Report-Alex-Hess.pdf']
walk=['SLIDE_READY_SUMMARY.txt','inputs-and-preparation.json','integration-checks.json','performance-summary.json','sampling-table.csv','test-cases.csv','fresh-python-tests.log','fresh-verification.log','fresh-integration.log','walk-sampling-slide.png']
walk += [f'{name}-benchmark.json' for name in ['walk-1km','walk-stride1','walk-stride2','walk-stride5','walk-stride10']]
files={p for pattern in patterns for p in root.glob(pattern) if p.is_file() and not p.name.endswith('-partial.json')}
files.update(root/p for p in explicit if (root/p).is_file()); files.update(root/'results/2026-12-08-walk'/p for p in walk)
files=sorted(files)
for p in files:
 name=str(p.relative_to(root))
 assert not any(x in p.parts for x in ['private-runkeeper','build','node_modules','.venv-analysis','__pycache__'])
 assert not name.endswith(('.wtns','.zkey','.ptau'))
 if p.suffix in ['.pem','.json','.md','.mjs','.py','.log','.tex','.txt']:
  text=p.read_text()
  assert not re.search(r'-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----|gh[pousr]_[A-Za-z0-9]{25,}|sk-[A-Za-z0-9]{25,}',text), f'Secret marker in {name}'
manifest={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
archive=root/'deliverables/cs6496-private-distance-source.zip';archive.parent.mkdir(exist_ok=True)
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED) as z:
 for p in files:z.write(p,'cs6496-private-distance/'+str(p.relative_to(root)))
 z.writestr('cs6496-private-distance/SOURCE_MANIFEST.json',json.dumps(manifest,indent=2)+'\n')
with zipfile.ZipFile(archive) as z:assert z.testzip() is None
print(json.dumps({'path':str(archive),'files':len(files),'bytes':archive.stat().st_size,'excluded':'raw personal recordings, salts, private witnesses, private keys, ceremony/build artifacts, private conversations, superseded drafts'}))
