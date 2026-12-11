// Local circuit-specific setup: research/demo only, not a deployment ceremony.
import {spawnSync} from 'node:child_process';
import fs from 'node:fs';
import crypto from 'node:crypto';
const [capacity='16',power='17',mode='local']=process.argv.slice(2);
const dir=`zk/gps/build/${capacity}/`,pot=`zk/gps/build/pot${power}.ptau`;
function run(args){const t=performance.now();const r=spawnSync(process.execPath,['node_modules/snarkjs/build/cli.cjs',...args],{encoding:'utf8',maxBuffer:10_000_000});fs.appendFileSync(dir+'setup.log',r.stdout+r.stderr);console.log(args.slice(0,3).join(' '),r.status,((performance.now()-t)/1000).toFixed(1)+'s');if(r.status!==0)throw Error(r.stderr||r.stdout);}
if(mode==='local'&&!fs.existsSync(pot)){
 run(['powersoftau','new','bn128',power,pot+'.initial']);
 run(['powersoftau','contribute',pot+'.initial',pot+'.contribution','--name=LOCAL_DEVELOPMENT_ONLY','-e='+crypto.randomBytes(48).toString('hex')]);
 run(['powersoftau','prepare','phase2',pot+'.contribution',pot]);
 fs.writeFileSync(pot+'.WARNING','Single-machine development parameters. Not an audited or multiparty ceremony.');
}
if(!fs.existsSync(pot))throw Error('Missing ptau file');
if(!fs.existsSync(pot+'.WARNING')&&!fs.existsSync(pot.replace('.ptau','.provenance.json')))throw Error('Parameters have no completed local-setup marker or verified download provenance; refusing possibly partial file');
run(['groth16','setup',dir+`gps${capacity}.r1cs`,pot,dir+'initial.zkey']);
run(['zkey','contribute',dir+'initial.zkey',dir+'development.zkey','--name=LOCAL_DEVELOPMENT_ONLY','-e='+crypto.randomBytes(48).toString('hex')]);
run(['zkey','export','verificationkey',dir+'development.zkey',dir+'verification_key.json']);
