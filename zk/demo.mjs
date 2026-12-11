import fs from 'node:fs/promises';
import {spawnSync} from 'node:child_process';
import {performance} from 'node:perf_hooks';
import os from 'node:os';
import * as snarkjs from 'snarkjs';
const base='zk/build/';
function witness(input,name,expect=true){
 const r=spawnSync(process.execPath,[base+'distance16_js/generate_witness.js',base+'distance16_js/distance16.wasm',base+input,base+name],{encoding:'utf8'});
 if((r.status===0)!==expect)throw Error('Unexpected witness result: '+input+' '+r.stdout+r.stderr);
 return r.status===0;
}
const t=performance.now();witness('input_6km.json','six.wtns');const witnessMs=performance.now()-t;
const vkey=JSON.parse(await fs.readFile(base+'verification_key.json'));
const proveStart=performance.now();
const {proof,publicSignals}=await snarkjs.groth16.prove(base+'dev_final.zkey',base+'six.wtns');
const proveMs=performance.now()-proveStart;
const verifyStart=performance.now();const verified=await snarkjs.groth16.verify(vkey,publicSignals,proof);const verifyMs=performance.now()-verifyStart;
if(!verified)throw Error('Valid proof rejected');
await fs.writeFile(base+'proof.json',JSON.stringify(proof,null,2));
await fs.writeFile(base+'public.json',JSON.stringify(publicSignals,null,2));
const altered=[...publicSignals];altered[0]=(BigInt(altered[0])+1n).toString();
const changedThresholdRejected=!(await snarkjs.groth16.verify(vkey,altered,proof));
const alteredC=[...publicSignals];alteredC[1]=(BigInt(alteredC[1])+1n).toString();
const changedCommitmentRejected=!(await snarkjs.groth16.verify(vkey,alteredC,proof));
const badInput=JSON.parse(await fs.readFile(base+'input_6km.json'));
badInput.step[0]+=1;await fs.writeFile(base+'bad_step.json',JSON.stringify(badInput));
const invalidStepRejected=!witness('bad_step.json','bad_step.wtns',false);
const belowThresholdRejected=!witness('input_3km.json','three.wtns',false);
const badCoordinate=JSON.parse(await fs.readFile(base+'input_6km.json'));
badCoordinate.coords[0][0]+=1;await fs.writeFile(base+'bad_coordinate.json',JSON.stringify(badCoordinate));
const changedPrivateCoordinateRejected=!witness('bad_coordinate.json','bad_coordinate.wtns',false);
const constraintTests={};
for(const [name,mutate] of [
 ['smaller_step',x=>x.step[0]-=1],
 ['segment_flag_tamper',x=>x.start[1]=1],
 ['non_boolean_flag',x=>x.start[1]=2],
 ['negative_coordinate',x=>x.coords[0][0]=-1],
 ['oversized_coordinate',x=>x.coords[0][0]=2**31],
]){
 const input=JSON.parse(await fs.readFile(base+'input_6km.json'));mutate(input);
 await fs.writeFile(base+name+'.json',JSON.stringify(input));
 constraintTests[name]=!witness(name+'.json',name+'.wtns',false);
}
if(!Object.values(constraintTests).every(Boolean))throw Error('Constraint test failed');
const result={label:'SINGLE RUN / 16 SLOT INTEGER CARTESIAN TRACE / LOCAL DEVELOPMENT SETUP',
 date:new Date().toISOString(),node:process.version,platform:os.platform(),architecture:os.arch(),
 cpu:os.cpus()[0]?.model,verified,constraintTests,belowThresholdRejected,invalidStepRejected,
 changedThresholdRejected,changedCommitmentRejected,changedPrivateCoordinateRejected,
 witnessMs,proveMs,verifyMs,proofJsonBytes:Buffer.byteLength(JSON.stringify(proof)),
 publicSignalCount:publicSignals.length,publicSignalNames:['thresholdCm','saltedTraceCommitment'],
 caveats:['Lat/lon to Cartesian conversion happens OUTSIDE the circuit.',
 'No sensor authenticity, physical-travel guarantee, or prior publication of commitment.',
 'Development-only setup on one machine; unaudited circuit.',
 'One timing run, not a repeated benchmark or scalability result.',
 'Proof size is compact JSON bytes, not compressed binary proof size.']};
if(![belowThresholdRejected,invalidStepRejected,changedThresholdRejected,changedCommitmentRejected,changedPrivateCoordinateRejected].every(Boolean))throw Error('Negative test failed');
await fs.writeFile('results/zk-demo.json',JSON.stringify(result,null,2)+'\n');
console.log(JSON.stringify(result,null,2));process.exit(0);
