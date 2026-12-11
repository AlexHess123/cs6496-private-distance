import fs from 'node:fs/promises';
import {verifyAuthenticatedPacket} from './attestation.mjs';
const [packetPath,attestationPath,recorderKeyPath,policyPath,keyPath='verifier_bundle_gps/verification_key.json']=process.argv.slice(2);
if(!policyPath){console.error('Usage: node zk/gps/verify-authenticated.mjs packet.json attestation.json TRUSTED-recorder-public.pem EXPECTED-policy.json [TRUSTED-verification-key.json]');process.exit(2);}
try{
 const [packet,a,pub,policy,key]=await Promise.all([fs.readFile(packetPath).then(JSON.parse),fs.readFile(attestationPath).then(JSON.parse),fs.readFile(recorderKeyPath,'utf8'),fs.readFile(policyPath).then(JSON.parse),fs.readFile(keyPath).then(JSON.parse)]);
 // Never accept an attacker-provided clock override from a policy file.
 delete policy.now;
 const ok=await verifyAuthenticatedPacket(packet,key,a,pub,policy);
 console.log(ok?'DISTANCE PROOF AND TRUSTED-SIGNER ATTESTATION VERIFIED (prototype; no sensor authentication)':'REJECTED');process.exit(ok?0:1);
}catch(e){console.error('Rejected:',e.message);process.exit(1);}
