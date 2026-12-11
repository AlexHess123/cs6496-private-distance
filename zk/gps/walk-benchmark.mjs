import {MAX_CHUNKS} from './limits.mjs';
// Sequential trials. Witness/proof/verification timed separately; setup excluded.
import fs from 'node:fs/promises';
import crypto from 'node:crypto';
import os from 'node:os';
import {performance} from 'node:perf_hooks';
import {createRequire} from 'node:module';
import * as snarkjs from 'snarkjs';
import {buildPoseidon} from 'circomlibjs';
import {makeCommitment} from './commit.mjs';
import {manifestDigest,verifyPacket} from './verify-packet.mjs';
const [inputFile,name='sixteen',runText='3',resultsDir='results/2026-12-01']=process.argv.slice(2);
await fs.mkdir(resultsDir,{recursive:true});const runs=Number(runText);
if(!inputFile||!Number.isInteger(runs)||runs<1||runs>10||!/^[a-z0-9-]+$/.test(name))throw Error('Input, result name, 1..10 trials required');
const base=JSON.parse(await fs.readFile(inputFile));
if(base.capacity!==16||!Array.isArray(base.chunks)||base.chunks.length<1||base.chunks.length>MAX_CHUNKS)throw Error('Invalid chunk capacity/count');
const dir='zk/gps/build/16/';
const key=JSON.parse(await fs.readFile(dir+'verification_key.json'));const p=await buildPoseidon();
const require=createRequire(import.meta.url);const buildCalculator=require('./build/16/gps16_js/witness_calculator.js');
const calculator=await buildCalculator(await fs.readFile(dir+'gps16_js/gps16.wasm'));
const trials=[];let last;
for(let run=0;run<runs;run++){
 const salt=BigInt('0x'+crypto.randomBytes(31).toString('hex')).toString();
 const packet={format:'private-distance-chunks-v1',capacity:16,goalCm:base.goalCm,keySha256:crypto.createHash('sha256').update(JSON.stringify(key)).digest('hex'),chunks:[]};
 let commitmentMs=0,witnessMs=0,proveMs=0;
 for(let i=0;i<base.chunks.length;i++){
  let t=performance.now();const input=await makeCommitment({...base.chunks[i],salt},p);commitmentMs+=performance.now()-t;
  t=performance.now();const bytes=await calculator.calculateWTNSBin(input,1);await fs.writeFile(dir+'benchmark.wtns',new Uint8Array(bytes));witnessMs+=performance.now()-t;
  t=performance.now();const {proof,publicSignals}=await snarkjs.groth16.prove(dir+'development.zkey',dir+'benchmark.wtns');proveMs+=performance.now()-t;
  packet.chunks.push({proof,publicSignals});
 }
 packet.manifestDigest=manifestDigest(packet);
 const t=performance.now();const verified=await verifyPacket(packet,key,packet.manifestDigest);const verifyMs=performance.now()-t;
 if(!verified)throw Error('Valid proof packet rejected');
 const result={run,commitmentMs,witnessMs,proveMs,verifyMs,verified,chunks:packet.chunks.length,packetJsonBytes:Buffer.byteLength(JSON.stringify(packet)),proofJsonBytesTotal:packet.chunks.reduce((sum,c)=>sum+Buffer.byteLength(JSON.stringify(c.proof)),0)};
 await fs.writeFile(`private-runkeeper/2026-12-08/${name}-last-salt.json`,JSON.stringify({salt}));trials.push(result);console.log(name,JSON.stringify(result));last=packet;
 await fs.writeFile(`${resultsDir}/${name}-partial.json`,JSON.stringify(trials,null,2));
}
function stats(field){const v=trials.map(t=>t[field]).sort((a,b)=>a-b);const mean=v.reduce((a,b)=>a+b)/v.length;return {n:v.length,min:v[0],median:v.length%2?v[(v.length-1)/2]:(v[v.length/2-1]+v[v.length/2])/2,max:v.at(-1),mean,sampleStddev:v.length>1?Math.sqrt(v.reduce((s,x)=>s+(x-mean)**2,0)/(v.length-1)):null};}
const summary={date:new Date().toISOString(),label:'GPS conversion checked in circuit; linked 16-slot Groth16 proofs; single-party development setup',node:process.version,cpu:os.cpus()[0]?.model,platform:os.platform(),arch:os.arch(),totalMemoryBytes:os.totalmem(),trialCount:runs,trialPolicy:'Sequential in one process; no warm-up discarded; loaded calculator/Poseidon initialization and setup excluded; first trial retained',statistics:Object.fromEntries(['commitmentMs','witnessMs','proveMs','verifyMs','packetJsonBytes','proofJsonBytesTotal'].map(k=>[k,stats(k)])),trials,sourceInput:inputFile,privateDataExcludedFromPacket:true,processMaxRssKiB:process.resourceUsage().maxRSS,memoryCaveat:'Lifetime high-water RSS of this Node process, not per-proof incremental memory; not used as a scaling memory benchmark'};
await fs.writeFile(`${resultsDir}/${name}-benchmark.json`,JSON.stringify(summary,null,2)+'\n');
await fs.mkdir('private-runkeeper/2026-12-08/packets',{recursive:true});await fs.writeFile(`private-runkeeper/2026-12-08/packets/${name}-packet.json`,JSON.stringify(last,null,2));
process.exit(0);
