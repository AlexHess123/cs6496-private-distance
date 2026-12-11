"""Generate Circom with fixed constants and capacity; retain exact source for review."""
import argparse
from pathlib import Path
from model import Q,R_CM,OFFSET,SIN,COS
p=argparse.ArgumentParser();p.add_argument('--points',type=int,default=16);a=p.parse_args()
if not 2<=a.points<=1000:raise ValueError('Capacity must be 2..1000')
code=r'''pragma circom 2.2.3;
include "../../node_modules/circomlib/circuits/poseidon.circom";
include "../../node_modules/circomlib/circuits/comparators.circom";

// Fixed-point floor multiplication. The nonnegative shifted quotient is a hint,
// but quotient/remainder ranges and the equality constrain it uniquely.
template MulQ() {
 signal input a; signal input b; signal output out;
 signal shifted; signal quotient; signal remainder;
 shifted <== a*b+16*Q*Q;
 quotient <-- shifted \ Q;
 remainder <-- shifted % Q;
 component qb=Num2Bits(45); qb.in <== quotient;
 component rb=Num2Bits(40); rb.in <== remainder;
 shifted === quotient*Q+remainder;
 out <== quotient-16*Q;
}
template Normalize() {
 signal input angle; signal output out; signal rem;
 out <-- (angle*Q) \ 900000000;
 rem <-- (angle*Q) % 900000000;
 angle*Q === out*900000000+rem;
 component ob=Num2Bits(41);ob.in <== out;
 component rb=Num2Bits(30);rb.in <== rem;
 component bound=LessThan(30);bound.in[0] <== rem;bound.in[1] <== 900000000;bound.out===1;
}
template Trig() {
 signal input u; signal output sine; signal output cosine;
 var sc[8]=SINCOEF;
 var cc[9]=COSCOEF;
 component sq=MulQ();sq.a <== u;sq.b <== u;
 signal sh[8]; signal ch[9];
 component sm[7];component cm[8];
 sh[0] <== sc[7];ch[0] <== cc[8];
 for(var i=0;i<7;i++){sm[i]=MulQ();sm[i].a <== sh[i];sm[i].b <== sq.out;sh[i+1] <== sc[6-i]+sm[i].out;}
 for(var i=0;i<8;i++){cm[i]=MulQ();cm[i].a <== ch[i];cm[i].b <== sq.out;ch[i+1] <== cc[7-i]+cm[i].out;}
 component sx=MulQ();sx.a <== sh[7];sx.b <== u;
 sine <== sx.out;cosine <== ch[8];
}
template Convert() {
 // Shifted E7 latitude and longitude; ranges are enforced before folding.
 signal input lat;signal input lon;signal output xyz[3];
 component lb=Num2Bits(31);lb.in <== lat;
 component ob=Num2Bits(32);ob.in <== lon;
 component lr=LessEqThan(31);lr.in[0] <== lat;lr.in[1] <== 1800000000;lr.out===1;
 component orng=LessEqThan(32);orng.in[0] <== lon;orng.in[1] <== 3600000000;orng.out===1;
 component ls=LessThan(31);ls.in[0] <== lat;ls.in[1] <== 900000000;
 component os=LessThan(32);os.in[0] <== lon;os.in[1] <== 1800000000;
 signal absLat;signal absLon;
 absLat <== (1-2*ls.out)*(lat-900000000);
 absLon <== (1-2*os.out)*(lon-1800000000);
 component quadrant=LessThan(31);quadrant.in[0] <== 900000000;quadrant.in[1] <== absLon;
 signal folded;folded <== absLon+quadrant.out*(1800000000-2*absLon);
 component nu=Normalize();nu.angle <== absLat;
 component nv=Normalize();nv.angle <== folded;
 component lt=Trig();lt.u <== nu.out;
 component ot=Trig();ot.u <== nv.out;
 signal sl;signal so;signal co;
 sl <== (1-2*ls.out)*lt.sine;
 so <== (1-2*os.out)*ot.sine;
 co <== (1-2*quadrant.out)*ot.cosine;
 component xx=MulQ();xx.a <== lt.cosine;xx.b <== co;
 component yy=MulQ();yy.a <== lt.cosine;yy.b <== so;
 component radius[3];component cb[3];
 for(var j=0;j<3;j++){
  radius[j]=MulQ();
  if(j==0){radius[j].a <== xx.out;}
  if(j==1){radius[j].a <== yy.out;}
  if(j==2){radius[j].a <== sl;}
  radius[j].b <== RADIUS;
  xyz[j] <== radius[j].out+OFFSET;
  cb[j]=Num2Bits(31);cb[j].in <== xyz[j];
 }
}
template GPSDistance(N) {
 signal input lat[N];signal input lon[N];signal input start[N];signal input step[N-1];
 signal input salt;signal input thresholdCm;signal input commitment;
 signal input startLink;signal input endLink;
 component first=Poseidon(4);component last=Poseidon(4);
 first.inputs[0] <== salt;first.inputs[1] <== lat[0];first.inputs[2] <== lon[0];first.inputs[3] <== 649620261202;
 last.inputs[0] <== salt;last.inputs[1] <== lat[N-1];last.inputs[2] <== lon[N-1];last.inputs[3] <== 649620261202;
 first.out===startLink;last.out===endLink;
 component init=Poseidon(3);init.inputs[0] <== salt;init.inputs[1] <== N;init.inputs[2] <== 649620261201;
 component hash[N];component xyz[N];
 for(var i=0;i<N;i++){
  start[i]*(start[i]-1)===0;
  xyz[i]=Convert();xyz[i].lat <== lat[i];xyz[i].lon <== lon[i];
  hash[i]=Poseidon(4);
  if(i==0){hash[i].inputs[0] <== init.out;}else{hash[i].inputs[0] <== hash[i-1].out;}
  hash[i].inputs[1] <== lat[i];hash[i].inputs[2] <== lon[i];hash[i].inputs[3] <== start[i];
 }
 start[0]===1;hash[N-1].out===commitment;
 component tb=Num2Bits(36);tb.in <== thresholdCm;
 // Individual chunks may claim zero; the aggregate verifier requires a positive goal.
 signal square[N-1][3];signal norm[N-1];signal ss[N-1];signal ns[N-1];signal safe[N-1];signal total[N];
 component sb[N-1];component nb[N-1];component low[N-1];component high[N-1];component tiny[N-1];
 total[0] <== 0;
 for(var i=0;i<N-1;i++){
  for(var j=0;j<3;j++){square[i][j] <== (xyz[i+1].xyz[j]-xyz[i].xyz[j])*(xyz[i+1].xyz[j]-xyz[i].xyz[j]);}
  norm[i] <== square[i][0]+square[i][1]+square[i][2];
  nb[i]=Num2Bits(64);nb[i].in <== norm[i];sb[i]=Num2Bits(31);sb[i].in <== step[i];
  ss[i] <== step[i]*step[i];ns[i] <== (step[i]+1)*(step[i]+1);
  low[i]=LessEqThan(64);low[i].in[0] <== ss[i];low[i].in[1] <== norm[i];low[i].out===1;
  high[i]=LessThan(64);high[i].in[0] <== norm[i];high[i].in[1] <== ns[i];high[i].out===1;
  tiny[i]=LessThan(31);tiny[i].in[0] <== step[i];tiny[i].in[1] <== 4;
  safe[i] <== (1-tiny[i].out)*(step[i]-4);
  total[i+1] <== total[i]+(1-start[i+1])*safe[i];
 }
 component totalBits=Num2Bits(41);totalBits.in <== total[N-1];
 component goal=LessEqThan(41);goal.in[0] <== thresholdCm;goal.in[1] <== total[N-1];goal.out===1;
}
component main {public [thresholdCm,commitment,startLink,endLink]} = GPSDistance(CAPACITY);
'''
# Circom globals expressed as compile-time functions to avoid unsupported global vars.
code=code.replace('SINCOEF',str(SIN)).replace('COSCOEF',str(COS)).replace('RADIUS',str(R_CM)).replace('OFFSET',str(OFFSET)).replace('CAPACITY',str(a.points)).replace('Q',str(Q))
# Q replacement does not touch template names: restore their original stable names.
code=code.replace('Mul'+str(Q),'MulQ')
out=Path(__file__).parent/f'gps{a.points}.circom';out.write_text(code)
print(out)
