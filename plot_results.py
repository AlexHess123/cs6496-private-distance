import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
root=Path(__file__).parent
rows=json.loads((root/'results/2026-12-01/summary.json').read_text())[:4]
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42})
fig,axes=plt.subplots(1,2,figsize=(6.7,2.55),layout='constrained')
x=[r['points'] for r in rows]
for ax,field,title,ylabel in [(axes[0],'proveMs','Proof generation','Seconds per activity'),(axes[1],'verifyMs','Verification','Milliseconds per activity')]:
 stats=[json.loads((root/f'results/2026-12-01/points{n}-benchmark.json').read_text())['statistics'][field] for n in x]
 factor=.001 if field=='proveMs' else 1
 y=[s['median']*factor for s in stats]
 ax.errorbar(x,y,yerr=[[s['median']*factor-s['min']*factor for s in stats],[s['max']*factor-s['median']*factor for s in stats]],fmt='o-',color='#117F69',capsize=3,lw=1.4)
 ax.set(title=title,xlabel='GPS samples',ylabel=ylabel,xlim=(-20,1050));ax.grid(axis='y',alpha=.22);ax.set_ylim(bottom=0)
fig.savefig(root/'paper/performance.pdf');fig.savefig(root/'paper/performance.png',dpi=180);plt.close(fig)
