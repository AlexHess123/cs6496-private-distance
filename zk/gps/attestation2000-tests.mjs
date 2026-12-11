// Local synthetic integration test. The private witness never leaves build/.
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import crypto from 'node:crypto';
import {generateRecorderKeys,issueRecording,verifyAuthenticatedPacket} from './attestation.mjs';
import {MAX_CHUNKS} from './limits.mjs';
const dir='zk/gps/build/16/';
const result=JSON.parse(await fs.readFile('results/2026-12-03/points2000-benchmark.json'));
assert.equal(result.trialCount,3);assert(result.trials.every(x=>x.verified&&x.chunks===134));
const packet=JSON.parse(await fs.readFile('verifier_bundle_gps/points2000-packet.json'));
const key=JSON.parse(await fs.readFile('verifier_bundle_gps/verification_key.json'));
const base=JSON.parse(await fs.readFile(dir+'activity2000.json'));
assert.equal(base.chunks.length,MAX_CHUNKS);
// All chunks share this private salt. Read its constrained witness entry from
// the completed last trial, then recompute commitments from the source samples.
const symbols=(await fs.readFile(dir+'gps16.sym','utf8')).trim().split('\n').map(s=>s.split(','));
const saltIndex=Number(symbols.find(s=>s[3]==='main.salt')?.[1]);assert(Number.isInteger(saltIndex)&&saltIndex>=0);
const bytes=await fs.readFile(dir+'benchmark.wtns');assert.equal(bytes.subarray(0,4).toString(),'wtns');
let offset=12,fieldSize=0,witnessOffset=0,witnessLength=0;
for(let i=0;i<bytes.readUInt32LE(8);i++){
 const id=bytes.readUInt32LE(offset),length=Number(bytes.readBigUInt64LE(offset+4));offset+=12;
 if(id===1)fieldSize=bytes.readUInt32LE(offset);
 if(id===2){witnessOffset=offset;witnessLength=length;}
 offset+=length;
}
assert(fieldSize>0&&witnessOffset>0&&(saltIndex+1)*fieldSize<=witnessLength);
let salt=0n;for(let j=fieldSize-1;j>=0;j--)salt=(salt<<8n)+BigInt(bytes[witnessOffset+saltIndex*fieldSize+j]);
const keys=generateRecorderKeys(),now=Math.floor(Date.now()/1000);
const policy={activityId:'synthetic-2000-demo',audience:'cs6496-verifier',challenge:crypto.randomBytes(16).toString('hex'),minimumGoalCm:500000};
const a=await issueRecording({...policy,chunks:base.chunks,salt:String(salt),issuedAt:now,expiresAt:now+3600,keySha256:packet.keySha256},keys.privateKey);
assert.equal(a.recording.length,134);
for(let i=0;i<a.recording.length;i++)assert.deepEqual(a.recording[i],packet.chunks[i].publicSignals.slice(1));
const checks=[];
async function check(name,p,att,pub,pol,expected){const ok=await verifyAuthenticatedPacket(p,key,att,pub,pol);assert.equal(ok,expected,name);checks.push({name,passed:true});}
await check('Full 134-proof packet and signed source commitments',packet,a,keys.publicKey,policy,true);
await check('Unknown signing key',packet,a,generateRecorderKeys().publicKey,policy,false);
await check('Wrong expected activity',packet,a,keys.publicKey,{...policy,activityId:'other'},false);
await check('Wrong verifier challenge',packet,a,keys.publicKey,{...policy,challenge:'other'},false);
await check('Goal above the proved claim',packet,a,keys.publicKey,{...policy,minimumGoalCm:500001},false);
await check('Changed signed expiry',packet,{...a,expiresAt:a.expiresAt+1},keys.publicKey,policy,false);
const removed=structuredClone(packet);removed.chunks.pop();await check('Missing last chunk',removed,a,keys.publicKey,policy,false);
const changed=structuredClone(packet);changed.chunks.at(-1).publicSignals[1]='1';await check('Changed final commitment',changed,a,keys.publicKey,policy,false);
const reordered=structuredClone(packet);[reordered.chunks[0],reordered.chunks[1]]=[reordered.chunks[1],reordered.chunks[0]];await check('Reordered chunks',reordered,a,keys.publicKey,policy,false);
const out='verifier_bundle_gps/authenticated-2000-demo';await fs.mkdir(out,{recursive:true});
await fs.writeFile(out+'/attestation.json',JSON.stringify(a,null,2));
await fs.writeFile(out+'/recorder-public.pem',keys.publicKey.export({type:'spki',format:'pem'}));
await fs.writeFile(out+'/policy.json',JSON.stringify(policy,null,2));
await fs.writeFile('results/2026-12-03/points2000-attestation-tests.json',JSON.stringify({checks,passed:true,scope:'Simulated signer over synthetic source samples; private witness salt reused locally only; no sensor authenticity',privateSigningKeySaved:false},null,2));
console.log(checks.length+' full-size recorder integration checks passed');process.exit(0);
