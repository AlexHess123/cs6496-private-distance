"""Generate route-free tables and a slide-ready figure from completed walk tests."""
import json,csv
from pathlib import Path
root=Path(__file__).resolve().parent;out=root/'results/2026-12-08-walk'
a=json.loads((out/'inputs-and-preparation.json').read_text());checks=json.loads((out/'integration-checks.json').read_text());perf=json.loads((out/'performance-summary.json').read_text())
assert checks['allPassed'] and all(w['trialCount']==3 and all(t['verified'] for t in w['trials']) for w in perf['workloads'])
by={w['name']:w for w in perf['workloads']};rows=[]
for r in a['rows']:
 s=by[r['name']]['statistics'];rows.append(dict(stride=r['stride'],points=r['points'],proofs=r['proofs'],distance_m=round(r['sampled_distance_m'],2),sampling_loss_m=round(r['sampling_loss_m'],2),loss_pct=round(100*r['sampling_loss_m']/a['reference_e7_spherical_m'],2),conservative_m=r['conservative_m'],goal_m=r['goal_m'],prove_s=round(s['proveMs']['median']/1000,3),verify_ms=round(s['verifyMs']['median'],2),packet_kib=round(s['packetJsonBytes']['median']/1024,2)))
with (out/'sampling-table.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
cases=a['preparation_checks']+checks['cases']
with (out/'test-cases.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=['test','stage','expected','observed','passed','elapsedMs']);w.writeheader();w.writerows(cases)
s=by['walk-1km']['statistics']
text=f'''REAL WALK: PRIVATE DISTANCE VERIFICATION
62 recorded points over 14 minutes; 5 linked proofs.
Reference: full E7 spherical recording = {a['reference_e7_spherical_m']:.2f} m.
Conservative counted distance = 1,191.30 m. Not physical ground truth.

1 km CLAIM: all three generated proof packets verified.
Median proving: {s['proveMs']['median']/1000:.2f} seconds.
Median verification: {s['verifyMs']['median']:.1f} milliseconds.
Compact JSON packet: {s['packetJsonBytes']['median']/1024:.2f} KiB.
Three sequential trials on {by['walk-1km']['cpu']}. Proving excludes setup, initialization, witness preparation and signing.

TESTS: {len(cases)} expected outcomes observed ({len(a['preparation_checks'])} preparation checks + {checks['checks']} integration checks).
Unsupported 1.2 km and 1 mile claims rejected by preparation; boundary tested at 1,191.30 m / 1,191.31 m.
Separately forcing an unsupported threshold into a witness failed circuit constraints.
Altered claims/commitments, reordered/missing chunks and corrupt proof rejected.
Recorder tests accepted a matching approval and rejected unknown key, wrong challenge, expired or altered approval.
IMPORTANT: repeated valid approval before expiry ACCEPTED, confirming missing replay protection.

DOWNSAMPLING: same 100 m goal for all sampling variants, three sequential trials each.
'''
for r in rows:text+=f"Every {r['stride']:2} point(s): {r['points']:2} points, {r['proofs']} proofs, {r['prove_s']:.3f} s proving, {r['distance_m']:.2f} m sampled distance, {r['sampling_loss_m']:.2f} m loss ({r['loss_pct']:.2f}%).\n"
text+='''
SPEAKING CUE
I tested the prototype on a GPS recording from my own walk. All three one-kilometre proof packets verified. Unsupported claims and tampered packets were rejected. Downsampling made proving faster, but lost substantial recorded distance on this trace. The recorder remains simulated, and replay protection remains unfinished.

LIMITS
One user-reported walk, one device export and one laptop. Three repeats describe this workload only. No sensor authentication, physical-travel guarantee or deployment security claim. Do not show the raw GPX, private input JSON or salt files in the presentation. All packets remain local; only aggregate results appear here.
'''
(out/'SLIDE_READY_SUMMARY.txt').write_text(text)
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11})
fig,ax=plt.subplots(1,2,figsize=(12,4.6),layout='constrained');labels=[f"{r['points']} points\nstride {r['stride']}" for r in rows]
ax[0].bar(labels,[r['prove_s'] for r in rows],color='#008F8B');ax[0].set_ylabel('Median proving time (seconds)');ax[0].set_title('Fewer points reduce proving time')
ax[1].bar(labels,[r['distance_m'] for r in rows],color='#3065A8');ax[1].axhline(a['reference_e7_spherical_m'],color='#C15B25',linestyle='--',label='Full recorded trace');ax[1].set_ylabel('Sampled spherical distance (metres)');ax[1].set_title('Skipping points loses recorded distance');ax[1].legend()
for axis in ax:
 axis.spines[['top','right']].set_visible(False)
 for b in axis.patches:axis.annotate(f'{b.get_height():.2f}',(b.get_x()+b.get_width()/2,b.get_height()),ha='center',va='bottom',fontsize=10)
 axis.margins(y=.18)
fig.suptitle('Real Runkeeper walk: sampling cost and distance loss',fontsize=16,fontweight='bold');fig.supxlabel('Same 100 m claim; median of 3 sequential trials per variant. Distance reference is recorded data, not physical ground truth.',fontsize=9)
fig.savefig(out/'walk-sampling-slide.png',dpi=180);plt.close(fig)
print(text)
