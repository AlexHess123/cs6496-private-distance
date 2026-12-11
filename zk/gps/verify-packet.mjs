import {MAX_CHUNKS} from './limits.mjs';
import crypto from 'node:crypto';
import fs from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
import * as snarkjs from 'snarkjs';
export function manifestDigest(packet){
 const claims={format:packet.format,capacity:packet.capacity,goalCm:packet.goalCm,keySha256:packet.keySha256,signals:packet.chunks.map(c=>c.publicSignals)};
 return crypto.createHash('sha256').update(JSON.stringify(claims)).digest('hex');
}
export async function verifyPacket(packet,key,expectedDigest){
 if(key?.protocol!=='groth16'||key?.curve!=='bn128'||key?.nPublic!==4)return false;
 if(packet?.format!=='private-distance-chunks-v1'||packet.capacity!==16||!Array.isArray(packet.chunks)||packet.chunks.length===0||packet.chunks.length>MAX_CHUNKS)return false;
 if(!Number.isSafeInteger(packet.goalCm)||packet.goalCm<=0||packet.goalCm>=2**36)return false;
 const keyHash=crypto.createHash('sha256').update(JSON.stringify(key)).digest('hex');
 if(packet.keySha256!==keyHash)return false;
 if(!packet.chunks.every(c=>c&&Array.isArray(c.publicSignals)&&c.publicSignals.length===4&&c.proof))return false;
 const digest=manifestDigest(packet);
 if(packet.manifestDigest!==digest||(expectedDigest&&digest!==expectedDigest))return false;
 let sum=0n;
 for(let i=0;i<packet.chunks.length;i++){
  const c=packet.chunks[i];if(!Array.isArray(c.publicSignals)||c.publicSignals.length!==4)return false;
  // Canonical nonnegative field strings avoid ambiguous numeric encodings.
  const field=21888242871839275222246405745257275088548364400416034343698204186575808495617n; // pinned ffjavascript BN254 scalar field
  if(!c.publicSignals.every(x=>typeof x==='string'&&x.length<=77&&/^(0|[1-9][0-9]*)$/.test(x)&&BigInt(x)<field))return false;
  const threshold=BigInt(c.publicSignals[0]);if(threshold>=2n**36n)return false;
  if(i&&packet.chunks[i-1].publicSignals[3]!==c.publicSignals[2])return false;
  try{if(!await snarkjs.groth16.verify(key,c.publicSignals,c.proof))return false;}catch{return false;}
  sum+=threshold;
 }
 return sum===BigInt(packet.goalCm);
}
if(process.argv[1]===fileURLToPath(import.meta.url)){
 const [file='verifier_bundle_gps/points100-packet.json',keyPath='verifier_bundle_gps/verification_key.json',expected]=process.argv.slice(2);
 try{const packet=JSON.parse(await fs.readFile(file));const key=JSON.parse(await fs.readFile(keyPath));const ok=await verifyPacket(packet,key,expected);console.log(ok?'PUBLIC GPS DISTANCE PROOFS VERIFIED':'INVALID PACKET');process.exit(ok?0:1);}catch(e){console.error('Verification error:',e.message);process.exit(1);}
}
