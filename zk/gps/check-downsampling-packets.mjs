import fs from 'node:fs/promises';
import {verifyPacket} from './verify-packet.mjs';
const inputs=JSON.parse(await fs.readFile('results/2026-12-03/downsampling-inputs.json'));
const key=JSON.parse(await fs.readFile('verifier_bundle_gps/verification_key.json'));const checks=[];
for(const row of inputs.rows){
 const p=JSON.parse(await fs.readFile(`verifier_bundle_gps/${row.name}-packet.json`));
 const verified=await verifyPacket(p,key,p.manifestDigest);if(!verified)throw Error('Packet failed: '+row.name);
 if(p.goalCm!==row.goal_cm||p.chunks.length!==row.chunks)throw Error('Wrong workload metadata');
 checks.push({name:row.name,verified,manifestDigest:p.manifestDigest});
}
await fs.writeFile('results/2026-12-03/public-packet-checks.json',JSON.stringify(checks,null,2));console.log('Independently verified '+checks.length+' sampling packets');process.exit(0);
