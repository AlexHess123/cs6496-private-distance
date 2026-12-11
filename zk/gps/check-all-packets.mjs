import fs from 'node:fs/promises';
import {verifyPacket} from './verify-packet.mjs';
const key=JSON.parse(await fs.readFile('verifier_bundle_gps/verification_key.json'));
const checks=[];
const [outputFile='results/2026-12-01/public-verification-checks.json',...requested]=process.argv.slice(2);
const names=requested.length?requested:['points16','points100','points500','points1000','public-gpx'];
for(const name of names){
 const p=JSON.parse(await fs.readFile(`verifier_bundle_gps/${name}-packet.json`));
 const verified=await verifyPacket(p,key,p.manifestDigest);
 if(!verified)throw Error('Verification failed '+name);
 const expectedRootKeys=['capacity','chunks','format','goalCm','keySha256','manifestDigest'];
 if(JSON.stringify(Object.keys(p).sort())!==JSON.stringify(expectedRootKeys.sort()))throw Error('Unexpected packet data');
 for(const c of p.chunks)if(JSON.stringify(Object.keys(c).sort())!==JSON.stringify(['proof','publicSignals']))throw Error('Unexpected chunk data');
 checks.push({name,verified,proofs:p.chunks.length,publicSignalCount:p.chunks.length*4,manifestDigest:p.manifestDigest});
}
await fs.writeFile(outputFile,JSON.stringify({date:new Date().toISOString(),packets:checks},null,2)+'\n');
console.log(JSON.stringify(checks));process.exit(0);
