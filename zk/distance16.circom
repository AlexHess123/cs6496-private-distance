pragma circom 2.2.3;
include "../../node_modules/circomlib/circuits/poseidon.circom";
include "../../node_modules/circomlib/circuits/comparators.circom";

// Research prototype: exactly 16 offset Cartesian points in centimetres.
// No latitude/longitude conversion, timestamps, sensor authentication, or geofence here.
// Witness supplies integer sqrt hints; constraints enforce their exact floor values.
template Distance(N) {
    signal input coords[N][3];
    signal input start[N];
    signal input salt;
    signal input step[N-1];
    signal input thresholdCm;
    signal input commitment;
    component coordBits[N][3];
    component hashInit = Poseidon(2);
    hashInit.inputs[0] <== salt;
    hashInit.inputs[1] <== N;
    component hashes[N];
    for (var i=0;i<N;i++) {
        start[i]*(start[i]-1) === 0;
        hashes[i] = Poseidon(5);
        if (i==0) { hashes[i].inputs[0] <== hashInit.out; }
        else { hashes[i].inputs[0] <== hashes[i-1].out; }
        for (var j=0;j<3;j++) {
            coordBits[i][j]=Num2Bits(31);
            coordBits[i][j].in <== coords[i][j];
            hashes[i].inputs[j+1] <== coords[i][j];
        }
        hashes[i].inputs[4] <== start[i];
    }
    start[0] === 1;
    hashes[N-1].out === commitment;
    component thresholdBits = Num2Bits(36);
    thresholdBits.in <== thresholdCm;
    signal square[N-1][3];
    signal squaredNorm[N-1];
    signal stepSquared[N-1];
    signal nextSquared[N-1];
    signal safeStep[N-1];
    signal contribution[N-1];
    signal sums[N];
    component stepBits[N-1];
    component normBits[N-1];
    component floorLower[N-1];
    component floorUpper[N-1];
    component tiny[N-1];
    sums[0] <== 0;
    for (var i=0;i<N-1;i++) {
        for (var j=0;j<3;j++) {
            square[i][j] <== (coords[i+1][j]-coords[i][j])*(coords[i+1][j]-coords[i][j]);
        }
        squaredNorm[i] <== square[i][0]+square[i][1]+square[i][2];
        normBits[i] = Num2Bits(64);
        normBits[i].in <== squaredNorm[i];
        stepBits[i] = Num2Bits(31);
        stepBits[i].in <== step[i];
        stepSquared[i] <== step[i]*step[i];
        nextSquared[i] <== (step[i]+1)*(step[i]+1);
        floorLower[i]=LessEqThan(64);
        floorLower[i].in[0] <== stepSquared[i];
        floorLower[i].in[1] <== squaredNorm[i];
        floorLower[i].out === 1;
        floorUpper[i]=LessThan(64);
        floorUpper[i].in[0] <== squaredNorm[i];
        floorUpper[i].in[1] <== nextSquared[i];
        floorUpper[i].out === 1;
        tiny[i]=LessThan(31);
        tiny[i].in[0] <== step[i];
        tiny[i].in[1] <== 2;
        // Remove 2 cm per included step to cover rounding each 3D endpoint
        // by at most 0.5 cm per axis (2 * sqrt(3)/2 < 2 cm).
        safeStep[i] <== (1-tiny[i].out)*(step[i]-2);
        contribution[i] <== (1-start[i+1])*safeStep[i];
        sums[i+1] <== sums[i]+contribution[i];
    }
    component totalBits=Num2Bits(36);
    totalBits.in <== sums[N-1];
    component goal=LessEqThan(36);
    goal.in[0] <== thresholdCm;
    goal.in[1] <== sums[N-1];
    goal.out === 1;
}
component main {public [thresholdCm,commitment]} = Distance(16);
