pragma circom 2.2.3;
include "../../node_modules/circomlib/circuits/poseidon.circom";
include "../../node_modules/circomlib/circuits/comparators.circom";

// Fixed-point floor multiplication. The nonnegative shifted quotient is a hint,
// but quotient/remainder ranges and the equality constrain it uniquely.
template MulQ() {
 signal input a; signal input b; signal output out;
 signal shifted; signal quotient; signal remainder;
 shifted <== a*b+16*1099511627776*1099511627776;
 quotient <-- shifted \ 1099511627776;
 remainder <-- shifted % 1099511627776;
 component qb=Num2Bits(45); qb.in <== quotient;
 component rb=Num2Bits(40); rb.in <== remainder;
 shifted === quotient*1099511627776+remainder;
 out <== quotient-16*1099511627776;
}
template Normalize() {
 signal input angle; signal output out; signal rem;
 out <-- (angle*1099511627776) \ 900000000;
 rem <-- (angle*1099511627776) % 900000000;
 angle*1099511627776 === out*900000000+rem;
 component ob=Num2Bits(41);ob.in <== out;
 component rb=Num2Bits(30);rb.in <== rem;
 component bound=LessThan(30);bound.in[0] <== rem;bound.in[1] <== 900000000;bound.out===1;
}
template Trig() {
 signal input u; signal output sine; signal output cosine;
 var sc[8]=[1727108826179, -710245036334, 87622969206, -5147643110, 176406948, -3956970, 62586, -735];
 var cc[9]=[1099511627776, -1356468100068, 278912573549, -22939639695, 1010737361, -27709939, 517966, -7022, 72];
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
  radius[j].b <== 637100000;
  xyz[j] <== radius[j].out+637100002;
  cb[j]=Num2Bits(31);cb[j].in <== xyz[j];
 }
}
template GPSDistance(N) {
 signal input lat[N];signal input lon[N];signal input start[N];signal input step[N-1];
 signal input timeMs[N]; signal input salt;signal input thresholdCm;signal input commitment;
 signal input startLink;signal input endLink;
 component first=Poseidon(5);component last=Poseidon(5);
 first.inputs[0] <== salt;first.inputs[1] <== lat[0];first.inputs[2] <== lon[0];first.inputs[3] <== 649620261215;
 last.inputs[0] <== salt;last.inputs[1] <== lat[N-1];last.inputs[2] <== lon[N-1];last.inputs[3] <== 649620261215;
 first.inputs[4] <== timeMs[0];last.inputs[4] <== timeMs[N-1];first.out===startLink;last.out===endLink;
 component init=Poseidon(3);init.inputs[0] <== salt;init.inputs[1] <== N;init.inputs[2] <== 649620261214;
 component clockBits[N];component hash[N];component xyz[N];
 for(var i=0;i<N;i++){
  start[i]*(start[i]-1)===0;
  xyz[i]=Convert();xyz[i].lat <== lat[i];xyz[i].lon <== lon[i];
  clockBits[i]=Num2Bits(48);clockBits[i].in <== timeMs[i];hash[i]=Poseidon(5);hash[i].inputs[4] <== timeMs[i];
  if(i==0){hash[i].inputs[0] <== init.out;}else{hash[i].inputs[0] <== hash[i-1].out;}
  hash[i].inputs[1] <== lat[i];hash[i].inputs[2] <== lon[i];hash[i].inputs[3] <== start[i];
 }
 start[0]===1;hash[N-1].out===commitment;
 component tb=Num2Bits(36);tb.in <== thresholdCm;
 // Individual chunks may claim zero; the aggregate verifier requires a positive goal.
 signal square[N-1][3];signal norm[N-1];signal ss[N-1];signal ns[N-1];signal safe[N-1];signal total[N];
 component sb[N-1];component nb[N-1];component low[N-1];component high[N-1];component tiny[N-1];
 component shortEnough[N-1];component elapsedBits[N-1];component speedOK[N-1];component movedTime[N-1];
 signal elapsed[N-1];signal active[N-1];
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
  // Nondecreasing even across gaps. Equal times only for gaps or zero-length padding.
  elapsed[i] <== timeMs[i+1]-timeMs[i];
  elapsedBits[i]=Num2Bits(48);elapsedBits[i].in <== elapsed[i];
  movedTime[i]=IsZero();movedTime[i].in <== elapsed[i];
  active[i] <== (1-start[i+1])*step[i];
  active[i]*movedTime[i].out===0;
  shortEnough[i]=LessEqThan(48);
  shortEnough[i].in[0] <== elapsed[i];shortEnough[i].in[1] <== 30000;
  (1-shortEnough[i].out)*active[i]===0;
  // 25 mph = 1.1176 cm/ms. Check the floored chord before the safety deduction.
  speedOK[i]=LessEqThan(63);speedOK[i].in[0] <== active[i]*10000;
  speedOK[i].in[1] <== elapsed[i]*11176;speedOK[i].out===1;
  total[i+1] <== total[i]+(1-start[i+1])*safe[i];
 }
 component totalBits=Num2Bits(41);totalBits.in <== total[N-1];
 component goal=LessEqThan(41);goal.in[0] <== thresholdCm;goal.in[1] <== total[N-1];goal.out===1;
}
component main {public [thresholdCm,commitment,startLink,endLink]} = GPSDistance(16);
