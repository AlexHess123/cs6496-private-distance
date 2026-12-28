import assert from 'node:assert/strict';
import {allocate} from '../zk/gps/wave-policy.mjs';
const batch=()=>[{thresholdCm:1500}];
assert.equal(allocate(batch(),3000)+allocate(batch(),1500),3000);
for(let n=1;n<=134;n++){
  const chunks=Array.from({length:n},(_,i)=>({thresholdCm:(i*347)%999}));
  const caps=chunks.map(c=>c.thresholdCm);
  const goal=allocate(chunks,18907);
  assert.equal(goal,Math.min(18907,caps.reduce((a,b)=>a+b)));
  assert.equal(goal,chunks.reduce((a,b)=>a+b.thresholdCm,0));
  chunks.forEach((c,i)=>assert(c.thresholdCm<=caps[i]&&c.thresholdCm>=0));
}
console.log('Allocation checks passed');
