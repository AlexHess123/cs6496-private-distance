import fs from 'node:fs';
const policy=JSON.parse(fs.readFileSync(new URL('./limits.json',import.meta.url)));
export const CHUNK_CAPACITY=policy.capacity;
export const MAX_INPUT_POINTS=policy.maxInputPoints;
if(CHUNK_CAPACITY!==16||!Number.isSafeInteger(MAX_INPUT_POINTS)||MAX_INPUT_POINTS<2)throw Error('Invalid GPS packet limits');
export const MAX_CHUNKS=Math.ceil((MAX_INPUT_POINTS-1)/(CHUNK_CAPACITY-1));
