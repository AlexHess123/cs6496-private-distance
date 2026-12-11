import fs from 'node:fs/promises';
import {spawnSync} from 'node:child_process';
import {buildPoseidon} from 'circomlibjs';
import {makeCommitment} from './commit.mjs';
const dir='zk/gps/build/16/';const p=await buildPoseidon();
const symbols=(await fs.readFile(dir+'gps16.sym','utf8')).trim().split('\n').map(s=>s.split(','));
const rows=[];
for(const file of (await fs.readdir(dir)).filter(f=>f.endsWith('-fixture.json'))){
 const fixture=JSON.parse(await fs.readFile(dir+file));const input=await makeCommitment(fixture.input,p);
 const path=dir+fixture.name+'-positive.json';const out=dir+fixture.name+'-positive.wtns';await fs.writeFile(path,JSON.stringify(input));
 const r=spawnSync(process.execPath,[dir+'gps16_js/generate_witness.js',dir+'gps16_js/gps16.wasm',path,out],{encoding:'utf8'});
 if(r.status!==0)throw Error(fixture.name+': '+r.stderr);
 const bytes=await fs.readFile(out);let offset=12,fieldSize=0,witnessOffset=0;
 for(let i=0;i<bytes.readUInt32LE(8);i++){const id=bytes.readUInt32LE(offset);const len=Number(bytes.readBigUInt64LE(offset+4));offset+=12;if(id===1)fieldSize=bytes.readUInt32LE(offset);if(id===2)witnessOffset=offset;offset+=len;}
 for(let i=0;i<16;i++)for(let j=0;j<3;j++){
  const sym=symbols.find(s=>s[3]===`main.xyz[${i}].xyz[${j}]`);const ix=Number(sym?.[1]);if(!Number.isInteger(ix)||ix<0)throw Error('Missing Cartesian symbol');
  const at=witnessOffset+ix*fieldSize;let value=0n;for(let k=fieldSize-1;k>=0;k--)value=(value<<8n)+BigInt(bytes[at+k]);
  if(value!==BigInt(fixture.expectedCartesian[i][j]))throw Error('Python/Circom conversion mismatch '+fixture.name);
 }
 rows.push({name:fixture.name,witnessAccepted:true,all48CartesianOutputsMatchIntegerReference:true});
}
await fs.writeFile('results/2026-12-01/gps-edge-tests.json',JSON.stringify(rows,null,2)+'\n');console.log(JSON.stringify(rows));process.exit(0);
