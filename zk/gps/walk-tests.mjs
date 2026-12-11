// Real-recording integration checks. Private inputs remain outside submission artifacts.
import fs from 'node:fs/promises';
import assert from 'node:assert/strict';
import crypto from 'node:crypto';
import {performance} from 'node:perf_hooks';
import {createRequire} from 'node:module';
import {manifestDigest,verifyPacket} from './verify-packet.mjs';
import {makeCommitment} from './commit.mjs';
import {generateRecorderKeys,issueRecording,verifyAuthenticatedPacket} from './attestation.mjs';
const dir='private-runkeeper/2026-12-08/';const out='results/2026-12-08-walk/';
const packet=JSON.parse(await fs.readFile(dir+'packets/walk-1km-packet.json'));const key=JSON.parse(await fs.readFile('zk/gps/build/16/verification_key.json'));const cases=[];
async function check(test,stage,expected,fn){const start=performance.now();const actual=await fn();assert.equal(actual,expected,test);cases.push({test,stage,expected:expected?'accept':'reject',observed:actual?'accept':'reject',passed:true,elapsedMs:performance.now()-start});}
await check('complete 1 km proof packet','public proof verification',true,()=>verifyPacket(packet,key,packet.manifestDigest));
async function altered(label,mutate){await check(label,'public proof verification',false,async()=>{const p=structuredClone(packet);mutate(p);p.manifestDigest=manifestDigest(p);return verifyPacket(p,key);});}
await altered('change chunk threshold and matching total',p=>{p.chunks[0].publicSignals[0]=(BigInt(p.chunks[0].publicSignals[0])+1n).toString();p.goalCm++;});
await altered('change trace commitment',p=>p.chunks[0].publicSignals[1]=(BigInt(p.chunks[0].publicSignals[1])+1n).toString());
await altered('change shared endpoint hash',p=>p.chunks[1].publicSignals[2]=(BigInt(p.chunks[1].publicSignals[2])+1n).toString());
await altered('reorder chunks',p=>[p.chunks[0],p.chunks[1]]=[p.chunks[1],p.chunks[0]]);
await altered('remove a chunk while keeping goal',p=>p.chunks.pop());
await altered('corrupt proof element A',p=>p.chunks[0].proof.pi_a[0]='1');
await altered('wrong verification-key digest',p=>p.keySha256='0'.repeat(64));
await check('wrong independently pinned manifest','activity identity check',false,()=>verifyPacket(packet,key,'0'.repeat(64)));
const base=JSON.parse(await fs.readFile(dir+'walk-1km.json'));const {salt}=JSON.parse(await fs.readFile(dir+'walk-1km-last-salt.json'));
const require=createRequire(import.meta.url);const calc=await require('./build/16/gps16_js/witness_calculator.js')(await fs.readFile('zk/gps/build/16/gps16_js/gps16.wasm'));
await check('force unsupported threshold past preparer','circuit witness generation',false,async()=>{const b=structuredClone(base.chunks[0]);b.thresholdCm=100000000;const input=await makeCommitment({...b,salt});try{await calc.calculateWTNSBin(input,1);return true;}catch{return false;}});
const keys=generateRecorderKeys(),now=Math.floor(Date.now()/1000);const policy={minimumGoalCm:100000,activityId:'local-walk-demo',audience:'local-demo-verifier',challenge:crypto.randomBytes(16).toString('hex'),now};
const envelope=await issueRecording({...policy,chunks:base.chunks,salt,issuedAt:now,expiresAt:now+3600,keySha256:packet.keySha256},keys.privateKey);
await check('matching recorder approval','authenticated proof verification',true,()=>verifyAuthenticatedPacket(packet,key,envelope,keys.publicKey,policy));
await check('unknown recorder key','authenticated proof verification',false,()=>verifyAuthenticatedPacket(packet,key,envelope,generateRecorderKeys().publicKey,policy));
await check('different verifier challenge','authenticated proof verification',false,()=>verifyAuthenticatedPacket(packet,key,envelope,keys.publicKey,{...policy,challenge:'different'}));
await check('expired recorder approval','authenticated proof verification',false,()=>verifyAuthenticatedPacket(packet,key,envelope,keys.publicKey,{...policy,now:now+3601}));
await check('altered approved commitment','authenticated proof verification',false,()=>{const a=structuredClone(envelope);a.recording[0][0]='1';return verifyAuthenticatedPacket(packet,key,a,keys.publicKey,policy);});
await check('repeat valid approval before expiry','documented limitation: no replay store',true,()=>verifyAuthenticatedPacket(packet,key,envelope,keys.publicKey,policy));
await fs.writeFile(dir+'recorder-approval.json',JSON.stringify(envelope));await fs.writeFile(dir+'recorder-public.pem',keys.publicKey.export({type:'spki',format:'pem'}));await fs.writeFile(dir+'recorder-policy.json',JSON.stringify(policy));
const summaries=[];for(const name of ['walk-1km','walk-stride1','walk-stride2','walk-stride5','walk-stride10']){const x=JSON.parse(await fs.readFile(dir+`packets/${name}-packet.json`));await check('independent reverification '+name,'saved packet verification',true,()=>verifyPacket(x,key,x.manifestDigest));const summary=JSON.parse(await fs.readFile(out+name+'-benchmark.json'));summaries.push({name,statistics:summary.statistics,trials:summary.trials,trialCount:summary.trialCount,cpu:summary.cpu,node:summary.node,trialPolicy:summary.trialPolicy});}
await fs.writeFile(out+'integration-checks.json',JSON.stringify({date:new Date().toISOString(),checks:cases.length,allPassed:true,cases,recorder:'Simulated local signer; no sensor authentication. Repeated acceptance before expiry is an explicitly demonstrated limitation.',privateSigningKeyPersisted:false},null,2));
await fs.writeFile(out+'performance-summary.json',JSON.stringify({workloads:summaries},null,2));console.log(JSON.stringify({checks:cases.length,allPassed:true,workloads:summaries.length}));process.exit(0);
