// Split a capped target as evenly as capacities allow. An intermediate
// wave claiming all available credit necessarily discloses chunk totals.
export function allocate(chunks,remaining) {
  let left=Math.min(remaining,chunks.reduce((n,c)=>n+c.thresholdCm,0));
  const goal=left;
  const sorted=[...chunks].sort((a,b)=>a.thresholdCm-b.thresholdCm);
  for(const [i,c] of sorted.entries()){
    c.thresholdCm=Math.min(c.thresholdCm,Math.ceil(left/(sorted.length-i)));
    left-=c.thresholdCm;
  }
  return goal;
}
