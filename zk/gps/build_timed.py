"""Generate a separate timed circuit from the original, preserving historical keys."""
from pathlib import Path
import subprocess, sys
profile = "field" if "--field" in sys.argv else "timed"

root = Path(__file__).resolve().parents[2]
gps = root/'zk/gps'
out = gps/'build'/profile
out.mkdir(exist_ok=True)
src = (gps/'gps16.circom').read_text()
def edit(old,new):
    global src
    if src.count(old)!=1:
        raise ValueError('Unexpected original circuit: '+old)
    src=src.replace(old,new)

edit('signal input salt;', 'signal input timeMs[N]; signal input salt;')
edit('first=Poseidon(4);component last=Poseidon(4);','first=Poseidon(5);component last=Poseidon(5);')
edit('first.out===startLink;', 'first.inputs[4] <== timeMs[0];last.inputs[4] <== timeMs[N-1];first.out===startLink;')
edit('component hash[N];','component clockBits[N];component hash[N];')
edit('hash[i]=Poseidon(4);','clockBits[i]=Num2Bits(48);clockBits[i].in <== timeMs[i];hash[i]=Poseidon(5);hash[i].inputs[4] <== timeMs[i];')
edit('total[0] <== 0;', '''component elapsedBits[N-1];component speedOK[N-1];component movedTime[N-1];
 signal elapsed[N-1];signal active[N-1];
 total[0] <== 0;''')
edit('total[i+1] <==', '''// Nondecreasing even across gaps. Equal times only for gaps or zero-length padding.
  elapsed[i] <== timeMs[i+1]-timeMs[i];
  elapsedBits[i]=Num2Bits(48);elapsedBits[i].in <== elapsed[i];
  movedTime[i]=IsZero();movedTime[i].in <== elapsed[i];
  active[i] <== (1-start[i+1])*step[i];
  active[i]*movedTime[i].out===0;
  // 25 mph = 1.1176 cm/ms. Check the floored chord before the safety deduction.
  speedOK[i]=LessEqThan(63);speedOK[i].in[0] <== active[i]*10000;
  speedOK[i].in[1] <== elapsed[i]*11176;speedOK[i].out===1;
  total[i+1] <==''')
src=src.replace('649620261201','649620261214').replace('649620261202','649620261215')
if profile=='field':
    edit('component elapsedBits[N-1];','component shortEnough[N-1];component elapsedBits[N-1];')
    edit('active[i]*movedTime[i].out===0;', '''active[i]*movedTime[i].out===0;
  shortEnough[i]=LessEqThan(48);
  shortEnough[i].in[0] <== elapsed[i];shortEnough[i].in[1] <== 30000;
  (1-shortEnough[i].out)*active[i]===0;''')
name='gps'+profile+'.circom'
(gps/name).write_text(src)
subprocess.run(['node','node_modules/circom2/cli.js','zk/gps/'+name,'--r1cs','--wasm','--O1','-o',str(out)],cwd=root,check=True)
subprocess.run(['node','zk/gps/setup.mjs',profile,'17','local'],cwd=root,check=True)
