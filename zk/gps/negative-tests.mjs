import fs from 'node:fs/promises';
import {spawnSync} from 'node:child_process';
import * as snarkjs from 'snarkjs';
import {buildPoseidon} from 'circomlibjs';
import {makeCommitment} from './commit.mjs';
const dir='zk/gps/build/16/';
const p=await buildPoseidon();const valid=JSON.parse(await fs.readFile(dir+'six.json'));
function witness(path,out,validExpected){
 const r=spawnSync(process.execPath,[dir+'gps16_js/generate_witness.js',dir+'gps16_js/gps16.wasm',path,out],{encoding:'utf8'});
 if(validExpected){if(r.status!==0)throw Error(r.stderr);return true;}
 if(r.status===0||!r.stderr.includes('Assert Failed'))throw Error('Expected constraint assertion, got '+r.stderr);
 return true;
}
const results=[];
for(const [name,mutate,recommit] of [
 ['changed_latitude_same_commitment',x=>x.lat[0]+=1,false],
 ['changed_longitude_same_commitment',x=>x.lon[0]+=1,false],
 ['changed_segment_flag_same_commitment',x=>x.start[1]=1,false],
 ['larger_sqrt_hint',x=>x.step[0]+=1,false],
 ['smaller_sqrt_hint',x=>x.step[0]-=1,false],
 ['invalid_latitude_recommitted',x=>x.lat[0]=1800000001,true],
 ['invalid_longitude_recommitted',x=>x.lon[0]=3600000001,true],
 ['negative_coordinate_recommitted',x=>x.lat[0]=-1,true],
 ['non_boolean_segment_recommitted',x=>x.start[1]=2,true],
 ['missing_first_segment_recommitted',x=>x.start[0]=0,true],
 ['threshold_above_lower_bound',x=>x.thresholdCm=600000,false],
 ['oversized_threshold',x=>x.thresholdCm=2**36,false],
]){
 let x=structuredClone(valid);mutate(x);if(recommit)x=await makeCommitment(x,p);
 const path=dir+name+'.json';await fs.writeFile(path,JSON.stringify(x));
 witness(path,dir+name+'.wtns',false);results.push({name,rejected:true,kind:'witness constraint assertion'});
}
const three=await makeCommitment(JSON.parse(await fs.readFile(dir+'three-base.json')),p);await fs.writeFile(dir+'three.json',JSON.stringify(three));
witness(dir+'three.json',dir+'three.wtns',false);results.push({name:'3km_at_5km_goal',rejected:true,kind:'witness constraint assertion'});
// Modify the constrained conversion directly in an otherwise valid witness. The
// source coordinates, their commitment and all public inputs remain unchanged.
const sym=(await fs.readFile(dir+'gps16.sym','utf8')).trim().split('\n');
for(const name of ['main.xyz[0].xyz[0]','main.xyz[0].lt.sine']){
 const row=sym.find(l=>l.split(',')[3]===name);if(!row)throw Error('Missing witness symbol '+name);
 const index=Number(row.split(',')[1]);if(index<0)throw Error('Optimized-away signal');
 const bytes=Buffer.from(await fs.readFile(dir+'six.wtns'));let off=12,fieldSize=0,witnessOffset=0;
 const sections=bytes.readUInt32LE(8);
 for(let i=0;i<sections;i++){const id=bytes.readUInt32LE(off);const len=Number(bytes.readBigUInt64LE(off+4));off+=12;if(id===1)fieldSize=bytes.readUInt32LE(off);if(id===2)witnessOffset=off;off+=len;}
 const at=witnessOffset+index*fieldSize;let value=0n;for(let i=fieldSize-1;i>=0;i--)value=(value<<8n)+BigInt(bytes[at+i]);value+=1n;
 for(let i=0;i<fieldSize;i++){bytes[at+i]=Number(value&255n);value>>=8n;}
 const path=dir+'tampered-'+index+'.wtns';await fs.writeFile(path,bytes);
 const accepted=await snarkjs.wtns.check(dir+'gps16.r1cs',path,{debug(){},info(){},warn(){},error(){}});
 if(accepted)throw Error('Altered conversion witness accepted');
 results.push({name:'altered_internal_conversion:'+name,rejected:true,kind:'R1CS witness validation'});
}
await fs.writeFile('results/2026-12-01/gps-negative-tests.json',JSON.stringify({date:new Date().toISOString(),cases:results},null,2)+'\n');
console.log(JSON.stringify({passed:results.length,cases:results.map(x=>x.name)}));process.exit(0);
