import fs from 'node:fs/promises';
import crypto from 'node:crypto';
import {buildPoseidon} from 'circomlibjs';
export const DOMAIN=649620261201n;
export async function makeCommitment(input,poseidon){
 const p=poseidon||await buildPoseidon();
 const salt=input.salt??BigInt('0x'+crypto.randomBytes(31).toString('hex')).toString();
 const timed=Array.isArray(input.timeMs);
 const domain=timed?649620261214n:DOMAIN;
 const clock=i=>timed?[BigInt(input.timeMs.at(i))]:[];
 let c=p.F.toObject(p([BigInt(salt),BigInt(input.lat.length),domain]));
 for(let i=0;i<input.lat.length;i++) c=p.F.toObject(p([c,BigInt(input.lat[i]),BigInt(input.lon[i]),BigInt(input.start[i]),...clock(i)]));
 const first=p.F.toObject(p([BigInt(salt),BigInt(input.lat[0]),BigInt(input.lon[0]),domain+1n,...clock(0)]));
 const last=p.F.toObject(p([BigInt(salt),BigInt(input.lat.at(-1)),BigInt(input.lon.at(-1)),domain+1n,...clock(-1)]));
 return {...input,salt:String(salt),commitment:c.toString(),startLink:first.toString(),endLink:last.toString()};
}
if(process.argv[1]?.endsWith('/commit.mjs')){
 const [src,dst]=process.argv.slice(2);if(!src||!dst)throw Error('Usage: commit.mjs input-base.json output.json');
 await fs.writeFile(dst,JSON.stringify(await makeCommitment(JSON.parse(await fs.readFile(src))),null,2));
 console.log('Committed private E7 coordinates and segment flags.');process.exit(0);
}
