// Local synthetic adversarial witness tests. Recommit after each mutation
// so rejection tests the time constraints independently of the hash.
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import {buildPoseidon} from 'circomlibjs';
import {makeCommitment} from './commit.mjs';
const field=process.argv.includes('--field');
const dir=field?'./build/field/gpsfield_js/':'./build/timed/gpstimed_js/';
const calculator=(await import(dir+'witness_calculator.js')).default;
import {spawnSync} from 'node:child_process';
const proc=spawnSync('python3',['-c',`
import sys,json
sys.path.insert(0,'zk/gps')
from adaptive import chunks
from speed import TimedPoint
print(json.dumps(next(chunks([(0,TimedPoint(0,0,1000)),(0,TimedPoint(0,.0001,11000))]))))
`],{encoding:'utf8'});
assert.equal(proc.status,0);
const base=JSON.parse(proc.stdout);
const poseidon=await buildPoseidon();
const wasm=await fs.readFile(new URL(dir+(field?'gpsfield.wasm':'gpstimed.wasm'),import.meta.url));
const commit=c=>makeCommitment({...c,salt:'13579'},poseidon);
async function check(name,change,valid=false,stale=false){
  const c=structuredClone(base);
  const old=await commit(c);
  change(c);
  const input=stale?{...old,...c}:await commit(c);
  const calc=await calculator(wasm);
  if(valid) await calc.calculateWTNSBin(input,1);
  else await assert.rejects(calc.calculateWTNSBin(input,1),/Assert Failed|Error in template/);
  console.log('PASS',name);
}
await check('valid and padded',()=>{},true);
await check('excess speed',c=>c.timeMs.fill(1100,1));
await check('simultaneous movement',c=>c.timeMs.fill(1000,1));
await check('reversed clock across gap',c=>{c.timeMs.fill(900,1);c.start[1]=1;c.thresholdCm=0});
await check('excluded gap cannot supply distance',c=>{c.start[1]=1});
await check('zero credit for simultaneous gap',c=>{c.start[1]=1;c.timeMs.fill(1000,1);c.thresholdCm=0},true);
await check('changed timestamp with original commitment',c=>c.timeMs.fill(11001,5),false,true);
await check('changed elapsed time with original commitment',c=>c.timeMs.fill(12000,1),false,true);

if(field){
  await check('30 second boundary',c=>c.timeMs.fill(31000,1),true);
  await check('reject 30.001 second credited span',c=>c.timeMs.fill(31001,1));
  await check('long break credited zero',c=>{c.timeMs.fill(90000,1);c.start[1]=1;c.thresholdCm=0},true);
}
