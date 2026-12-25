import {allocate} from './wave-policy.mjs';
// Local event simulator. Private chunks stay on the recorder/prover side.
import crypto from 'node:crypto';
import fs from 'node:fs/promises';
import {spawn} from 'node:child_process';
import {createInterface} from 'node:readline';
import {fileURLToPath} from 'node:url';
import {setTimeout as delay} from 'node:timers/promises';
import {buildPoseidon} from 'circomlibjs';
import {groth16} from 'snarkjs';
import {makeCommitment} from './commit.mjs';
import {generateRecorderKeys,issueRecording,verifyAuthenticatedPacket} from './attestation.mjs';
import {manifestDigest} from './verify-packet.mjs';
import {MAX_CHUNKS} from './limits.mjs';

const now = () => Math.floor(Date.now()/1000);
export class Organizer {
  #pending;
  #last;
  #count = 0;
  #total = 0;
  #seen = new Set();
  constructor(key, publicKey, goalCm) {
    if (!Number.isSafeInteger(goalCm) || goalCm<=0 || goalCm>=2**36) throw Error('Invalid event goal');
    this.key=key;
    this.publicKey=publicKey;
    this.goalCm=goalCm;
    this.activityId=crypto.randomUUID();
  }
  get passed(){return this.#total>=this.goalCm;}
  ping(){
    this.#pending={activityId:this.activityId,audience:'local-event',challenge:crypto.randomUUID(),
      issuedAt:now(),expiresAt:now()+300};
    return {...this.#pending};
  }
  async accept(packet,approval){
    const pending=this.#pending;
    if (!pending || approval?.issuedAt!==pending.issuedAt || approval.expiresAt!==pending.expiresAt) return false;
    if (!await verifyAuthenticatedPacket(packet,this.key,approval,this.publicKey,
      {...pending,minimumGoalCm:1})) return false;
    if (pending!==this.#pending || now()>=pending.expiresAt ||
        this.#count+packet.chunks.length>MAX_CHUNKS) return false;
    const signals=packet.chunks.map(c=>c.publicSignals);
    if (this.#last!==undefined && signals[0][2]!==this.#last) return false;
    const ids=new Set(signals.map(s=>s[1]));
    if (ids.size!==signals.length || [...ids].some(id=>this.#seen.has(id))) return false;
    for (const id of ids) this.#seen.add(id);
    this.#last=signals.at(-1)[3];
    this.#total+=packet.goalCm;
    this.#count+=signals.length;
    this.#pending=undefined;
    return true;
  }
}

async function main(){
  const flags=['--strict','--timed','--robust','--field','--summary'];
  const args=process.argv.slice(2);
  if(args.some(a=>a.startsWith('--')&&!flags.includes(a)) ||
     args.filter(a=>flags.slice(0,4).includes(a)).length>1) throw Error('Unknown or conflicting profile');
  const field=args.includes('--field');
  const summary=args.includes('--summary');
  const strict=process.argv.includes('--strict');
  const robust=field||process.argv.includes('--robust');
  if(robust&&strict) throw Error('Choose robust or strict');
  const timed=robust||strict||process.argv.includes('--timed');
  const [path,goal,seconds='300',mode='adaptive',speed='fast',loss='0.005']=args.filter(arg=>!flags.includes(arg));
  if (field && mode==='tenth') throw Error('Field profile requires adaptive or all');
  if (summary && Number(seconds)!==0) throw Error('Summary requires a single batch');
  if (!path || !['fast','realtime'].includes(speed)) throw Error('Expected GPX goalCm intervalSeconds mode fast|realtime loss');
  const dir=new URL(field?'./build/field/':timed?'./build/timed/':'./build/16/',import.meta.url);
  const key=JSON.parse(await fs.readFile(new URL('verification_key.json',dir)));
  const keySha256=crypto.createHash('sha256').update(JSON.stringify(key)).digest('hex');
  const {publicKey,privateKey}=generateRecorderKeys();
  const organizer=new Organizer(key,publicKey,Number(goal));
  const salt=BigInt('0x'+crypto.randomBytes(31).toString('hex')).toString();
  const poseidon=await buildPoseidon();
  const circuit=field?'gpsfield':timed?'gpstimed':'gps16';
  const calculator=await (await import(new URL(circuit+'_js/witness_calculator.js',dir))).default(
    await fs.readFile(new URL(circuit+'_js/'+circuit+'.wasm',dir)));
  const source=spawn('python3',[fileURLToPath(new URL('./adaptive.py',import.meta.url)),path,
    '--interval',seconds,'--mode',mode,'--loss',loss,'--prover-pipe',...(timed?[field?'--field':robust?'--robust':strict?'--strict':'--timed']:[])],{stdio:['ignore','pipe','inherit']});
  const done=new Promise(resolve=>source.on('close',resolve));
  const start=performance.now();
  let remaining=Number(goal),proofs=0,totalMs=0,finishMs=0,carry=[];
  for await (const line of createInterface({input:source.stdout})){
    const batch=JSON.parse(line);
    if (speed==='realtime') await delay(Math.max(0,batch.endSec*1000-(performance.now()-start)));
    if (organizer.passed) continue;
    const chunks=carry.concat(batch.chunks);
    const goalCm=allocate(chunks,remaining);
    if (!goalCm){carry=chunks;continue;}
    carry=[];
    const ping=organizer.ping();
    const t=performance.now();
    const approval=await issueRecording({...ping,chunks,salt,keySha256},privateKey);
    const packet={format:'private-distance-chunks-v1',capacity:16,keySha256,goalCm,chunks:[]};
    let proveMs=0;
    for (const c of chunks){
      const input=await makeCommitment({...c,salt},poseidon);
      const witness=await calculator.calculateWTNSBin(input,1);
      const before=performance.now();
      packet.chunks.push(await groth16.prove(fileURLToPath(new URL('development.zkey',dir)),witness));
      proveMs+=performance.now()-before;
    }
    packet.manifestDigest=manifestDigest(packet);
    if(!await organizer.accept(packet,approval)) throw Error('Wave rejected');
    const elapsed=performance.now()-t;
    if(await organizer.accept(packet,approval)) throw Error('Replay accepted');
    remaining-=goalCm;
    proofs+=chunks.length;
    totalMs+=elapsed;
    finishMs=elapsed;
    if(!summary) console.log(JSON.stringify({endSec:batch.endSec,proofs:chunks.length,proveMs:Math.round(proveMs),
      batchMs:Math.round(elapsed),verified:true,replayRejected:true}));
  }
  if(await done!==0) throw Error('GPX preparation failed');
  if(summary) console.log(JSON.stringify({goalCm:Number(goal),goalMet:organizer.passed}));
  else console.log(JSON.stringify({mode,timed,robust,field,seconds:Number(seconds),goalMet:organizer.passed,proofs,
    totalMs:Math.round(totalMs),lastBatchMs:Math.round(finishMs)}));
  return organizer.passed?0:2;
}
if(process.argv[1]===fileURLToPath(import.meta.url)){
  main().then(code=>process.exit(code)).catch(err=>{console.error(err.message);process.exit(1);});
}
