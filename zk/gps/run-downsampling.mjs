import fs from 'node:fs';
import {spawnSync} from 'node:child_process';
const inputs=JSON.parse(fs.readFileSync('results/2026-12-03/downsampling-inputs.json'));
// One workload at a time; no concurrent proving jobs contaminate timings.
for(const row of inputs.rows){
 const result=spawnSync(process.execPath,['zk/gps/benchmark.mjs',row.input,row.name,'3','results/2026-12-03'],{stdio:'inherit'});
 if(result.status!==0)throw Error('Benchmark failed: '+row.name);
}
