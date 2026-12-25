import assert from 'node:assert/strict';
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import {issue,verifyCapture} from '../field/import.mjs';
import {spawnSync} from 'node:child_process';
const dir=fs.mkdtempSync(path.join(os.tmpdir(),'fixture-'));
try{
  const {publicKey,privateKey}=crypto.generateKeyPairSync('ec',{namedCurve:'prime256v1'});
  const {x,y}=publicKey.export({format:'jwk'});
  const key=Buffer.concat([Buffer.from([4]),Buffer.from(x,'base64url'),Buffer.from(y,'base64url')]);
  const pin=crypto.createHash('sha256').update(key).digest('hex');
  const state=path.join(dir,'.private-distance-field');
  const now=Date.now();
  const session=issue(state,pin,1000);
  session.issued=now-25000;
  fs.writeFileSync(path.join(state,session.challenge+'.json'),JSON.stringify(session));
  const data={version:1,challenge:session.challenge,fixes:Array.from({length:11},(_,i)=>({
    ms:now-20000+i*2000,lat:0,lon:i*.00002,accuracy:4,simulated:false,rms:.01,steps:0}))};
  function signed(d){
    const payload=Buffer.from(JSON.stringify(d));
    return {publicKey:key.toString('base64'),payload:payload.toString('base64'),
      signature:crypto.sign('sha256',payload,privateKey).toString('base64')};
  }
  const env=signed(data);
  assert.equal(verifyCapture(env,state).review,1);
  assert.throws(()=>verifyCapture({...env,signature:'AAAA'},state));
  assert.throws(()=>verifyCapture({...env,publicKey:'AAAA'},state));
  assert.throws(()=>verifyCapture(env,state,'other'));
  for(const alter of [{simulated:true},{ms:0},{accuracy:-1},{lat:200}]){
    const d=structuredClone(data);Object.assign(d.fixes[1],alter);
    assert.throws(()=>verifyCapture(signed(d),state));
  }
  const walk=structuredClone(data);
  walk.fixes.forEach((p,i)=>{p.steps=i*3;p.rms=.18});
  assert.equal(verifyCapture(signed(walk),state).review,0);
  const file=path.join(dir,'test.gpscapture');
  fs.writeFileSync(file,JSON.stringify(env));
  const run=()=>spawnSync(process.execPath,['field/import.mjs','check',file],
    {env:{...process.env,HOME:dir},encoding:'utf8'});
  const check=run();
  assert.equal(check.status,0,check.stderr);
  assert.deepEqual(JSON.parse(check.stdout),{goalCm:1000,goalMet:true,signatureVerified:true,motion:'review'});
  assert.equal(run().status,1);
  console.log('Synthetic phone signature, motion, field proof and persistent replay checks passed');
}finally{fs.rmSync(dir,{recursive:true,force:true})}
