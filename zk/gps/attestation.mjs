import {MAX_CHUNKS} from './limits.mjs';
// Trust boundary: call issueRecording only inside a trusted recorder/service.
// The demo signer does not authenticate physical travel or GPS sensors.
import crypto from 'node:crypto';
import {makeCommitment} from './commit.mjs';
import {buildPoseidon} from 'circomlibjs';
import {verifyPacket} from './verify-packet.mjs';
const encode=x=>Buffer.from(JSON.stringify(x));
function payload(x){return {format:x.format,activityId:x.activityId,audience:x.audience,challenge:x.challenge,issuedAt:x.issuedAt,expiresAt:x.expiresAt,recordingPolicy:x.recordingPolicy,keySha256:x.keySha256,capacity:x.capacity,recording:x.recording};}
export function generateRecorderKeys(){return crypto.generateKeyPairSync('ed25519');}
export async function issueRecording({chunks,salt,activityId,audience,challenge,issuedAt,expiresAt,keySha256},privateKey){
 if(!Array.isArray(chunks)||!chunks.length||chunks.length>MAX_CHUNKS)throw Error('Invalid recording length');
 const p=await buildPoseidon();const recording=[];
 // Recompute roots from samples; never sign roots supplied by the athlete.
 for(const chunk of chunks){const c=await makeCommitment({...chunk,salt},p);recording.push([c.commitment,c.startLink,c.endLink]);}
 const body={format:'private-distance-recording-attestation-v1',activityId,audience,challenge,issuedAt,expiresAt,recordingPolicy:'prototype-signer-no-sensor-authentication',keySha256,capacity:16,recording};
 return {...body,signature:crypto.sign(null,encode(body),privateKey).toString('base64')};
}
export async function verifyAuthenticatedPacket(packet,key,attestation,trustedPublicKey,policy){
 try{
  const a=payload(attestation);const now=policy.now??Math.floor(Date.now()/1000);
  if(!Number.isSafeInteger(policy.minimumGoalCm)||policy.minimumGoalCm<=0||policy.minimumGoalCm>=2**36||packet.goalCm<policy.minimumGoalCm)return false;
  if(a.format!=='private-distance-recording-attestation-v1'||a.recordingPolicy!=='prototype-signer-no-sensor-authentication'||a.capacity!==16)return false;
  if(typeof policy.activityId!=='string'||!policy.activityId||typeof policy.audience!=='string'||!policy.audience||typeof policy.challenge!=='string'||!policy.challenge)return false;
  if(a.activityId!==policy.activityId||a.audience!==policy.audience||a.challenge!==policy.challenge)return false;
  if(!Number.isSafeInteger(a.issuedAt)||!Number.isSafeInteger(a.expiresAt)||!Number.isSafeInteger(now)||a.issuedAt>now||a.expiresAt<=now||a.expiresAt<=a.issuedAt)return false;
  if(!Array.isArray(a.recording)||a.recording.length!==packet.chunks.length||a.keySha256!==packet.keySha256)return false;
  const sig=Buffer.from(attestation.signature,'base64');if(sig.length!==64||sig.toString('base64')!==attestation.signature)return false;
  if(!crypto.verify(null,encode(a),trustedPublicKey,sig))return false;
  for(let i=0;i<a.recording.length;i++){
   if(!Array.isArray(a.recording[i])||a.recording[i].length!==3||!a.recording[i].every((v,j)=>v===packet.chunks[i].publicSignals[j+1]))return false;
  }
  return await verifyPacket(packet,key);
 }catch{return false;}
}
