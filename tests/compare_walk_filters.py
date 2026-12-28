"""Controlled straight 150 m walk. Test one known disturbance per trial."""
import random
from statistics import mean
from test_robust import run_case

rng=random.Random(6496)
for scenario in ['clean','jump','duplicate','poor_accuracy','small_jitter']:
    errors=[]
    for trial in range(20):
        times=list(range(0,121,5))
        pos=[1.25*t for t in times]
        quality=[5]*len(times)
        j=rng.randrange(2,len(pos)-2)
        if scenario=='jump':
            pos[j]+=rng.uniform(70,110)
        elif scenario=='duplicate':
            times.insert(j,times[j])
            pos.insert(j,pos[j]+rng.uniform(35,70))
            quality.insert(j,5)
        elif scenario=='poor_accuracy':
            quality[j]=65
            pos[j]+=rng.uniform(15,40)
        elif scenario=='small_jitter':
            pos=[p+rng.uniform(-2,2) for p in pos]
        old,new,_=run_case(pos,times,quality)
        errors.append((abs(old-150),abs(new-150)))
    print(scenario,*(round(mean(series),3) for series in zip(*errors)))
