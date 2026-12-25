// Local trusted Mac only. No raw capture data is sent to an event organizer.
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
const root=fileURLToPath(new URL('../',import.meta.url));
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
const requireThat=(ok,msg)=>{if(!ok) throw Error(msg)};
const home=path.join(os.homedir(),'.private-distance-field');
const keyPath=path.join(root,'zk/gps/build/field/verification_key.json');
const profile='field-30s-v1';
const keyDigest=()=>hash(fs.readFileSync(keyPath));

export function issue(dir,pin,goalCm,key=keyDigest()){
  requireThat(/^[a-f0-9]{64}$/.test(pin),'Check fingerprint on iPhone');
  requireThat(Number.isSafeInteger(goalCm)&&goalCm>0&&goalCm<2**36,'Invalid goal');
  fs.mkdirSync(dir,{recursive:true,mode:0o700});
  const challenge=crypto.randomBytes(16).toString('hex');
  const session={pin,goalCm,profile,key,challenge,issued:Date.now()};
  fs.writeFileSync(path.join(dir,challenge+'.json'),JSON.stringify(session),{flag:'wx',mode:0o600});
  return session;
}

export function verifyCapture(env,dir,key=keyDigest()){
  const bytes=Buffer.from(env.payload,'base64');
  const pub=Buffer.from(env.publicKey,'base64');
  const data=JSON.parse(bytes);
  requireThat(typeof data.challenge==='string'&&/^[a-f0-9]{32}$/.test(data.challenge),'Invalid challenge');
  const state=path.join(dir,data.challenge);
  const session=JSON.parse(fs.readFileSync(state+'.json'));
  requireThat(session.challenge===data.challenge&&session.profile===profile&&key===session.key,'Wrong session or key');
  requireThat(pub.length===65&&pub[0]===4&&hash(pub)===session.pin,'Unexpected phone key');
  const publicKey=crypto.createPublicKey({format:'jwk',key:{kty:'EC',crv:'P-256',
    x:pub.subarray(1,33).toString('base64url'),y:pub.subarray(33).toString('base64url')}});
  requireThat(crypto.verify('sha256',bytes,publicKey,Buffer.from(env.signature,'base64')),'Bad signature');
  const end=Date.now();
  requireThat(end>=session.issued&&end-session.issued<4*3600_000,'Expired session');
  const fixes=data.fixes;
  requireThat(data.version===1&&Array.isArray(fixes)&&fixes.length>=2&&fixes.length<=2000,'Invalid capture');
  let previous,review=0,observed=0;
  let anchor=fixes[0],energy=0,samples=0;
  const track=fixes.map(p=>{
    requireThat(Number.isSafeInteger(p.ms)&&p.ms>=session.issued-5000&&p.ms<=end+5000&&
      (!previous||p.ms>previous.ms)&&p.simulated===false,'Invalid timestamp or simulated fix');
    requireThat([p.lat,p.lon,p.accuracy].every(Number.isFinite)&&Math.abs(p.lat)<=90&&
      Math.abs(p.lon)<=180&&p.accuracy>=0,'Invalid location');
    requireThat((p.steps==null||(Number.isSafeInteger(p.steps)&&p.steps>=0))&&
      (p.rms==null||(Number.isFinite(p.rms)&&p.rms>=0)),'Invalid motion');
    if(previous && p.rms!=null){energy+=p.rms*p.rms;samples++;}
    previous=p;
    if(p.ms-anchor.ms>=15000){
      const seconds=(p.ms-anchor.ms)/1000;
      const rad=Math.PI/180;
      const distance=6371000*rad*Math.hypot(p.lat-anchor.lat,
        ((p.lon-anchor.lon+540)%360-180)*Math.cos(rad*(p.lat+anchor.lat)/2));
      if(seconds<=30&&distance>=seconds&&Math.max(anchor.accuracy,p.accuracy)<=30&&
         anchor.steps!=null&&p.steps!=null&&p.steps>=anchor.steps&&samples>=3){
        observed++;
        const cadence=(p.steps-anchor.steps)*60/seconds;
        if(cadence<45&&Math.sqrt(energy/samples)<.08) review++;
      }
      anchor=p;energy=0;samples=0;
    }
    return '<trkpt lat="'+p.lat+'" lon="'+p.lon+'"><time>'+new Date(p.ms).toISOString()+
      '</time><extensions><horizontalAccuracyMeters>'+p.accuracy+'</horizontalAccuracyMeters></extensions></trkpt>';
  }).join('');
  requireThat(!fs.existsSync(state+'.used'),'Already used');
  return {session,xml:'<gpx><trk><trkseg>'+track+'</trkseg></trk></gpx>',review,observed,
    consume:()=>fs.writeFileSync(state+'.used',hash(bytes),{flag:'wx',mode:0o600})};
}

function main(){
  const [action,arg,goal]=process.argv.slice(2);
  if(action==='start'){
    console.log(issue(home,arg,Number(goal)).challenge);
    return;
  }
  requireThat(action==='check'&&arg,'Expected start FINGERPRINT GOAL_CM or check FILE');
  requireThat(fs.statSync(arg).size<4_000_000,'Too large');
  const capture=verifyCapture(JSON.parse(fs.readFileSync(arg)),home);
  const temp=fs.mkdtempSync(path.join(os.tmpdir(),'local-proof-'));
  try {
    const file=path.join(temp,'capture.gpx');
    fs.writeFileSync(file,capture.xml,{mode:0o600});
    const proof=spawnSync(process.execPath,['zk/gps/waves.mjs',file,String(capture.session.goalCm),
      '0','adaptive','--field','--summary'],{cwd:root,encoding:'utf8'});
    requireThat([0,2].includes(proof.status),'Prover failed');
    const result=JSON.parse(proof.stdout);
    requireThat(result.goalCm===capture.session.goalCm&&result.goalMet===(proof.status===0),'Unexpected result');
    const reference=goal==null?null:Number(goal);
    if(reference!==null){
      requireThat(Number.isFinite(reference)&&reference>0,'Invalid reference distance');
      const report=spawnSync('python3',['field/compare.py',reference+'='+file],{cwd:root,encoding:'utf8'});
      requireThat(report.status===0,'Reference comparison failed');
      console.error('Private calibration',report.stdout);
    }
    capture.consume();
    console.log(JSON.stringify({...result,signatureVerified:true,motion:capture.review?'review':
        capture.observed?'no flag in observed windows':'insufficient evidence'}));
    process.exitCode=proof.status;
  } finally {fs.rmSync(temp,{recursive:true,force:true});}
}
if(process.argv[1]===fileURLToPath(import.meta.url)){
  try{main()}catch{console.error('Capture rejected. Check the phone key, unused challenge, clock, file and local field build.');process.exitCode=1}
}
