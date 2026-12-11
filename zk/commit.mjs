import fs from 'node:fs/promises';
import crypto from 'node:crypto';
import {buildPoseidon} from 'circomlibjs';
const p=await buildPoseidon();
for(const km of [3,6]){
 const input=JSON.parse(await fs.readFile(`zk/build/input_${km}km_base.json`));
 const salt=BigInt('0x'+crypto.randomBytes(31).toString('hex'));
 let c=p.F.toObject(p([salt,16]));
 for(let i=0;i<16;i++)c=p.F.toObject(p([c,...input.coords[i].map(BigInt),BigInt(input.start[i])]));
 input.salt=salt.toString();input.commitment=c.toString();
 await fs.writeFile(`zk/build/input_${km}km.json`,JSON.stringify(input,null,2));
}
console.log('Created salted Poseidon commitments. Private inputs remain local in zk/build.');
process.exit(0);
