"""Summarize the completed three-trial 2,000-point extension separately."""
import json
from pathlib import Path
ROOT=Path(__file__).parent
D=ROOT/'results/2026-12-03'
r=json.loads((D/'points2000-benchmark.json').read_text())
meta=json.loads((ROOT/'zk/gps/build/16/activity2000.meta.json').read_text())
assert r['trialCount']==3 and len(r['trials'])==3
assert all(t['verified'] and t['chunks']==134 for t in r['trials'])
assert meta['original_points']==2000 and meta['chunk_count']==134
auth=json.loads((D/'points2000-attestation-tests.json').read_text())
assert auth['passed'] and len(auth['checks'])==9 and all(x['passed'] for x in auth['checks'])
s=r['statistics']
result=dict(points=2000,proofs=134,trials=3,goal_m=5000,reference_m=meta['original_haversine_m'],conservative_lower_m=meta['conservative_lower_m'],prove_median_s=s['proveMs']['median']/1000,prove_min_s=s['proveMs']['min']/1000,prove_max_s=s['proveMs']['max']/1000,witness_median_s=s['witnessMs']['median']/1000,verify_median_ms=s['verifyMs']['median'],packet_median_bytes=s['packetJsonBytes']['median'],packet_median_kib=s['packetJsonBytes']['median']/1024,cpu=r['cpu'],node=r['node'])
(D/'points2000-summary.json').write_text(json.dumps(result,indent=2)+'\n')
text=(f"A separate three-trial extension on December 3 supports 2,000 source points using 134 unchanged 16-slot proofs. "
 f"A synthetic six-kilometre meridian proves a five-kilometre goal with median proving time {result['prove_median_s']:.2f} seconds "
 f"(observed range {result['prove_min_s']:.2f}--{result['prove_max_s']:.2f}), median full-packet verification {result['verify_median_ms']:.1f} milliseconds "
 f"and median compact JSON packet size {result['packet_median_kib']:.2f} KiB. "
 f"The conservative lower value is {result['conservative_lower_m']:.2f} metres. "
 "The point-limit extension changes only outer preparation, packet and signer checks; it does not change the circuit or setup key. "
 "Nine additional full-size recorder integration checks passed, including valid signed commitments and rejection of missing, reordered or altered chunks. Signature costs are not included in the distance-only timings. "
 "The source preparer rejects more than 2,000 points without truncation. The public verifier enforces at most 134 chunks, "
 "which can encode up to 2,011 distinct sample positions; padding does not authenticate an exact unpadded point count. "
 "These timing runs are separate from the December 1 table, and exclude setup, initialization, witness preparation and signatures in the same manner.\n")
(ROOT/'paper/extension2000-generated.tex').write_text(text)
print(json.dumps(result,indent=2))
