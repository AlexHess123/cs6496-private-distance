import {spawnSync} from 'node:child_process';
for(const [input,name] of [['activity100','points100'],['activity500','points500'],['activity1000','points1000'],['public-gpx','public-gpx']]){
 const r=spawnSync(process.execPath,['zk/gps/benchmark.mjs',`zk/gps/build/16/${input}.json`,name,'3'],{stdio:'inherit'});
 if(r.status!==0)process.exit(r.status||1);
}
