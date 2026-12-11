"""Explicitly downsample the same trace; preserve segment endpoints and gaps."""
import hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
from model import read_gpx_decimal,quantize,E7
from distance import Point,trace_distance_m
from prepare_chunks import chunk_trace
from experiments import circle
from make_samples import write_gpx
ROOT=Path(__file__).resolve().parents[2]

def retain_indices(length,stride):
    if type(stride) is not int or stride<1:raise ValueError('Positive integer stride required')
    if length<1:return []
    return sorted(set(range(0,length,stride))|{length-1})

def downsample(segments,stride):
    return [[segment[i] for i in retain_indices(len(segment),stride)] for segment in segments]

def write_exact(path,segments):
    root=ET.Element('gpx',version='1.1',creator='CS6496 explicit sampling experiment',xmlns='http://www.topografix.com/GPX/1/1')
    ET.SubElement(ET.SubElement(root,'metadata'),'desc').text='Derived sampling fixture; no physical recording authenticity asserted. Sampling stride is by index, not seconds.'
    trk=ET.SubElement(root,'trk')
    for segment in segments:
        s=ET.SubElement(trk,'trkseg')
        for p in segment:ET.SubElement(s,'trkpt',lat=str(p.lat),lon=str(p.lon))
    path.parent.mkdir(parents=True,exist_ok=True);ET.indent(root);ET.ElementTree(root).write(path,encoding='utf-8',xml_declaration=True)

def main():
    synthetic=ROOT/'samples/downsampling/source-circle-1000.gpx'
    write_gpx(synthetic,[circle(1000)])
    sources=[('circle',synthetic,500000),('public',ROOT/'samples/public/cerknicko-jezero.gpx',100000)]
    rows=[]
    for label,path,goal in sources:
        original=read_gpx_decimal(path)
        original_e7=trace_distance_m([[Point(quantize(p.lat)/E7,quantize(p.lon)/E7) for p in seg] for seg in original])
        for stride in [1,5,10]:
            segs=downsample(original,stride);name=f'downsample-{label}-stride{stride}';out=ROOT/f'samples/downsampling/{name}.gpx';write_exact(out,segs)
            inp,meta=chunk_trace(out,goal)
            base=ROOT/f'zk/gps/build/16/{name}.json';base.write_text(json.dumps(inp))
            sampled_e7=trace_distance_m([[Point(quantize(p.lat)/E7,quantize(p.lon)/E7) for p in seg] for seg in segs])
            rows.append(dict(name=name,source=str(path.relative_to(ROOT)),source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),stride=stride,input=str(base.relative_to(ROOT)),gpx=str(out.relative_to(ROOT)),points=sum(map(len,segs)),segments=len(segs),original_e7_haversine_m=original_e7,sampled_e7_haversine_m=sampled_e7,sampling_loss_m=original_e7-sampled_e7,conservative_lower_m=meta['conservative_lower_m'],conservative_gap_from_sampled_m=sampled_e7-meta['conservative_lower_m'],gap_from_original_m=original_e7-meta['conservative_lower_m'],chunks=len(inp['chunks']),goal_cm=goal))
    result=dict(policy='Retain every stride-th point independently within each segment; always retain both segment endpoints; no edge joins recording gaps. No timestamp or physical accuracy claims.',reference='Full source trace after E7 quantization, spherical Haversine; not physical ground truth.',rows=rows)
    (ROOT/'results/2026-12-03/downsampling-inputs.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(rows,indent=2))
if __name__=='__main__':main()
