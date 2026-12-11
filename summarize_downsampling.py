"""Summarize only completed verified sampling trials, then generate paper assets."""
import csv,json
from pathlib import Path
ROOT=Path(__file__).parent
D=ROOT/'results/2026-12-03'
inputs=json.loads((D/'downsampling-inputs.json').read_text())
rows=[]
for source in inputs['rows']:
    file=D/(source['name']+'-benchmark.json')
    result=json.loads(file.read_text())
    assert result['trialCount']==3 and len(result['trials'])==3 and all(t['verified'] for t in result['trials'])
    assert all(t['chunks']==source['chunks'] for t in result['trials'])
    stats=result['statistics']
    rows.append(dict(**source,prove_median_s=stats['proveMs']['median']/1000,prove_min_s=stats['proveMs']['min']/1000,prove_max_s=stats['proveMs']['max']/1000,witness_median_s=stats['witnessMs']['median']/1000,verification_median_ms=stats['verifyMs']['median'],packet_median_bytes=stats['packetJsonBytes']['median'],sampling_loss_percent=100*source['sampling_loss_m']/source['original_e7_haversine_m']))
(D/'downsampling-summary.json').write_text(json.dumps(rows,indent=2)+'\n')
with (D/'downsampling-summary.csv').open('w') as f:
    writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
lines=[r'\begin{table*}[t]',r'\centering\caption{Same-trace sampling: three sequential trials per variant. Loss compares sampled spherical distance with the full E7 source trace; the conservative lower bound additionally includes conversion, chord and per-edge deductions.}',r'\label{tab:sampling}',r'\begin{tabular}{llrrrrrr}\toprule',r'Trace & Stride & Points & Proofs & Sampling loss (m) & Lower bound (m) & Prove (s) & Verify (ms)\\\midrule']
for r in rows:
    label='Synthetic circle' if '-circle-' in r['name'] else 'Public GPX'
    lines.append(f"{label} & {r['stride']} & {r['points']} & {r['chunks']} & {r['sampling_loss_m']:.2f} & {r['conservative_lower_m']:.2f} & {r['prove_median_s']:.2f} & {r['verification_median_ms']:.1f}"+r'\\')
lines.extend([r'\bottomrule\end{tabular}',r'\end{table*}'])
# Find the actual measured rows rather than embedding estimates.
c=[r for r in rows if '-circle-' in r['name']];p=[r for r in rows if '-public-' in r['name']]
lines.extend([r'The same 1,000-point synthetic circle and 296-point public GPX source are each resampled with strides 1, 5 and 10. Sampling is by point index independently within each original segment; both endpoints are always retained. No timestamp interval or physical ground truth is inferred. Every variant proves the same goal within its trace family (5 km for the circle, 1 km for the public fixture). All 18 activity packets verified. These are separate December 3 runs, not reused December 1 timings.',
f"For the synthetic circle, retaining {c[-1]['points']} points reduced median proving time from {c[0]['prove_median_s']:.2f} to {c[-1]['prove_median_s']:.2f} seconds, while reducing the sampled distance by only {c[-1]['sampling_loss_m']:.2f} metres ({c[-1]['sampling_loss_percent']:.3f}\\%). Fewer edges also reduce the accumulated safety deduction: its conservative lower bound rises from {c[0]['conservative_lower_m']:.2f} to {c[-1]['conservative_lower_m']:.2f} metres. This is less conservatism, not a claim that the athlete travelled farther.",
f"The public fixture behaves differently. Retaining {p[-1]['points']} points lowers median proving time from {p[0]['prove_median_s']:.2f} to {p[-1]['prove_median_s']:.2f} seconds but removes {p[-1]['sampling_loss_m']:.2f} metres ({p[-1]['sampling_loss_percent']:.2f}\\%) from the sampled distance. This loss dominates the smaller per-edge deduction. A smooth synthetic route therefore cannot establish safe downsampling for an arbitrary recording.",r'\begin{figure*}[t]\centering\includegraphics[width=\textwidth]{downsampling-performance.pdf}\caption{Same-trace sampling costs and distance loss. Timing points show three-trial medians with min--max whiskers; distance loss is relative to the full sampled E7 reference, not physical accuracy.}\label{fig:sampling}\end{figure*}'])
(ROOT/'paper/downsampling-generated.tex').write_text('\n'.join(lines)+'\n')
print(json.dumps([{k:r[k] for k in ['name','points','prove_median_s','verification_median_ms','sampling_loss_m','conservative_lower_m']} for r in rows],indent=2))
