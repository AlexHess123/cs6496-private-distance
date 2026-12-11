import fs from 'node:fs/promises';
import {manifestDigest,verifyPacket} from './verify-packet.mjs';
const path='verifier_bundle_gps/points100-packet.json';
const base=JSON.parse(await fs.readFile(path));const key=JSON.parse(await fs.readFile('verifier_bundle_gps/verification_key.json'));
if(!await verifyPacket(base,key,base.manifestDigest))throw Error('Valid packet rejected');
const tests=[];
async function test(name,mutate,{rehash=false,expected=true}={}){
 const x=structuredClone(base);mutate(x);if(rehash)x.manifestDigest=manifestDigest(x);
 const ok=await verifyPacket(x,key,expected?base.manifestDigest:undefined);
 if(ok)throw Error('Invalid packet accepted: '+name);tests.push({name,rejected:true});
}
await test('changed_threshold_invalid_proof',p=>p.chunks[0].publicSignals[0]=(BigInt(p.chunks[0].publicSignals[0])+1n).toString(),{rehash:true,expected:false});
await test('changed_commitment_invalid_proof',p=>p.chunks[0].publicSignals[1]=(BigInt(p.chunks[0].publicSignals[1])+1n).toString(),{rehash:true,expected:false});
await test('changed_boundary_invalid_proof',p=>p.chunks[0].publicSignals[2]=(BigInt(p.chunks[0].publicSignals[2])+1n).toString(),{rehash:true,expected:false});
await test('disconnected_reordered_chunks',p=>[p.chunks[0],p.chunks[1]]=[p.chunks[1],p.chunks[0]],{rehash:true,expected:false});
await test('removed_chunk_same_goal',p=>p.chunks.pop(),{rehash:true,expected:false});
await test('modified_aggregate_goal',p=>p.goalCm+=1,{rehash:true,expected:false});
await test('invalid_key_digest',p=>p.keySha256='0'.repeat(64),{rehash:true,expected:false});
await test('malformed_proof',p=>p.chunks[0].proof={},{rehash:true,expected:false});
await test('noncanonical_public_input',p=>p.chunks[0].publicSignals[0]='0'+p.chunks[0].publicSignals[0],{rehash:true,expected:false});
await test('public_field_alias_rejected',p=>p.chunks[0].publicSignals[1]=(BigInt(p.chunks[0].publicSignals[1])+21888242871839275222246405745257275088548364400416034343698204186575808495617n).toString(),{rehash:true,expected:false});
await test('oversized_public_field_rejected',p=>p.chunks[0].publicSignals[1]='9'.repeat(1000),{rehash:true,expected:false});
// A shorter valid prefix is a different trace. It can meet a different goal,
// but must not pass when the caller pins the original activity manifest.
await test('valid_prefix_does_not_match_expected_activity',p=>{p.chunks.pop();p.goalCm=p.chunks.reduce((s,c)=>s+Number(c.publicSignals[0]),0);},{rehash:true,expected:true});
const prefix=structuredClone(base);prefix.chunks.pop();prefix.goalCm=prefix.chunks.reduce((s,c)=>s+Number(c.publicSignals[0]),0);prefix.manifestDigest=manifestDigest(prefix);
if(!await verifyPacket(prefix,key))throw Error('A mathematically valid different prefix should verify without the original expected digest');
await fs.writeFile(process.argv[2]||'results/2026-12-01/gps-packet-tests.json',JSON.stringify({date:new Date().toISOString(),validPacketVerified:true,cases:tests,documentedBoundary:'A valid different prefix verifies only when original expected manifest is not required; this is existence of submitted data, not authenticated activity identity.'},null,2)+'\n');
console.log(JSON.stringify({validPacketVerified:true,negativeChecks:tests.length}));process.exit(0);
