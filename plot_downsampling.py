import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).parent
rows=json.loads((ROOT/'results/2026-12-03/downsampling-summary.json').read_text())
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42})
fig,axes=plt.subplots(1,2,figsize=(6.7,2.5),layout='constrained')
for label,pattern,color,offset in [('Synthetic circle','-circle-','#117F69',-.16),('Public GPX','-public-','#B65B28',.16)]:
 r=sorted([r for r in rows if pattern in r['name']],key=lambda r:r['points'])
 axes[0].errorbar([x['points'] for x in r],[x['prove_median_s'] for x in r],yerr=[[x['prove_median_s']-x['prove_min_s'] for x in r],[x['prove_max_s']-x['prove_median_s'] for x in r]],fmt='o-',color=color,capsize=3,lw=1.3,label=label)
 r=sorted(r,key=lambda r:r['stride'])
 axes[1].bar([i+offset for i in range(3)],[x['sampling_loss_percent'] for x in r],width=.30,color=color,label=label)
axes[0].set(xlabel='Retained GPS points',ylabel='Proof generation (seconds)',title='Proof cost',ylim=(0,None));axes[0].legend(frameon=False)
axes[1].set(xticks=[0,1,2],xticklabels=['Keep all','Every 5th','Every 10th'],ylabel='Loss from full sampled distance (%)',title='Sampling loss',ylim=(0,None))
for ax in axes:ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True)
fig.savefig(ROOT/'paper/downsampling-performance.pdf');fig.savefig(ROOT/'paper/downsampling-performance.png',dpi=180)
