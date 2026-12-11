"""Download public phase-1 parameters and verify publisher's BLAKE2b checksum."""
import argparse,hashlib,json,re,urllib.request
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('power',type=int,choices=[17,19]);a=p.parse_args()
root=Path(__file__).resolve().parents[2]
line=next(s for s in (root/'node_modules/snarkjs/README.md').read_text().splitlines() if f'hez_final_{a.power}.ptau)' in s)
url=re.search(r'\]\((https://[^)]+)\)',line).group(1);expected=re.findall(r'[0-9a-f]{128}',line)[-1]
file=root/f'zk/gps/build/pot{a.power}.ptau';file.parent.mkdir(parents=True,exist_ok=True)
if not file.exists():
 print('Downloading',url,flush=True)
 urllib.request.urlretrieve(url,str(file)+'.partial')
 Path(str(file)+'.partial').rename(file)
h=hashlib.blake2b()
with file.open('rb') as f:
 for block in iter(lambda:f.read(4*1024*1024),b''):h.update(block)
if h.hexdigest()!=expected:raise ValueError('Published checksum mismatch; refusing parameter file')
meta=dict(url=url,expected_blake2b=expected,actual_blake2b=h.hexdigest(),bytes=file.stat().st_size,checksum_source='pinned snarkjs 0.7.6 README; independently matched official repository',purpose='public phase 1; circuit phase 2 remains single-party development')
file.with_suffix('.provenance.json').write_text(json.dumps(meta,indent=2)+'\n');print('Checksum verified',file,flush=True)
