// Development-only setup performed on one machine. Never deploy these keys.
import {spawnSync} from 'node:child_process';
import crypto from 'node:crypto';
import fs from 'node:fs';
const node=process.execPath;
function run(args){const t=Date.now();const r=spawnSync(node,['node_modules/snarkjs/build/cli.cjs',...args],{encoding:'utf8',maxBuffer:20_000_000});
fs.appendFileSync('zk/build/setup.log',r.stdout+r.stderr);console.log(args.slice(0,3).join(' ')+': '+r.status+' ('+((Date.now()-t)/1000).toFixed(1)+' s)');if(r.status!==0)throw Error(r.stderr||r.stdout);}
run(['powersoftau','new','bn128','15','zk/build/dev_0000.ptau']);
run(['powersoftau','contribute','zk/build/dev_0000.ptau','zk/build/dev_0001.ptau','--name=LOCAL_DEMO_ONLY','-e='+crypto.randomBytes(48).toString('hex')]);
run(['powersoftau','prepare','phase2','zk/build/dev_0001.ptau','zk/build/dev_final.ptau']);
run(['groth16','setup','zk/build/distance16.r1cs','zk/build/dev_final.ptau','zk/build/dev_0000.zkey']);
run(['zkey','contribute','zk/build/dev_0000.zkey','zk/build/dev_final.zkey','--name=LOCAL_DEMO_ONLY','-e='+crypto.randomBytes(48).toString('hex')]);
run(['zkey','export','verificationkey','zk/build/dev_final.zkey','zk/build/verification_key.json']);
fs.writeFileSync('zk/build/SETUP_WARNING.txt','LOCAL SINGLE-PARTY DEVELOPMENT SETUP. Not audited. Do not use for production or real claims.\n');
