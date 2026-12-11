# Design and security reasoning: checked GPS coordinates, December 1 revision

## Statement
For every 16-slot chunk, the Groth16 circuit proves knowledge of shifted E7 latitude/longitude integers, boolean segment-start flags, a secret salt and integer square-root hints such that:
1. Each latitude is in [-90,90] degrees and each longitude in [-180,180].
2. The private sequence and its flags match a salted Poseidon commitment, including a domain tag and capacity.
3. A fully constrained fixed-point conversion computes spherical Cartesian centimetre coordinates.
4. The sum of max(0, floor(chord_cm)-4) across edges that are not segment breaks is at least the public chunk threshold.
5. Public salted endpoint hashes bind the first and last coordinates.

Four public field elements per chunk: threshold in centimetres, trace commitment, first endpoint hash, last endpoint hash. The capacity is fixed and public. Different circuits/verification keys encode the algorithm constants; a verifier must trust the key-to-circuit mapping.

## Conversion and integer soundness
Q=2^40. Normalize absolute/folded angles to u=floor(abs_degrees_E7*Q/900000000). Longitude folds to [-90,90] with signed sine/cosine restoration. Evaluate Taylor sine through degree 15 and cosine through degree 16 at (pi/2)*u, using Horner form in z=floor(u*u/Q), round-to-nearest coefficients and floor arithmetic.

Every multiplication with fixed scaling has a witness quotient and remainder, but it is constrained by `a*b = out*Q + remainder`, remainder in [0,Q), and a bounded shifted quotient. A nonnegative shift 16*Q^2 supports signed intermediate values without using finite-field division as integer division. The largest constrained expressions are far below the BN254 scalar modulus. Since the normalized input lies in [0,Q], the recursively determined polynomial values remain small; malicious alternative quotients cannot satisfy the bounded equality modulo the field.

Normalization also constrains a quotient, a nonnegative remainder strictly smaller than 900000000, and their exact recomposition. Bounds precede all comparisons. Centimetre Cartesian outputs use 31 bits; squared coordinate differences sum to less than 3*2^62 < 2^64. Floor-root hints use 31 bits and inequalities s^2 <= norm < (s+1)^2. Both comparison inputs are range bounded. A 41-bit total is ample for the 15 steps of the reused circuit and accommodates 999 bounded steps at the generator's maximum capacity of 1,000 slots. Individual public thresholds are 36 bits.

## Conservative conversion error argument
This bound concerns E7 input coordinates on a sphere, not the original unrounded GPX or physical travel.
- Normalizing u adds less than 1/Q error; true sine/cosine as a function of u has derivative magnitude at most pi/2.
- The next omitted Taylor terms on [0,pi/2] are below 6.1e-12 (sine) and 5.3e-13 (cosine).
- Rounded coefficients contribute at most 4.5/Q. Horner floor errors contribute at most 8/Q because |z|<=1. The absolute coefficient-weighted derivative in z is below 10, so flooring z contributes below 10/Q. The final sine multiplication contributes below 1/Q. A deliberately loose per-trig bound is epsilon=50/Q+7e-12.
- Each horizontal product adds at most 2*epsilon+epsilon^2+1/Q. Multiplication by the sphere radius in centimetres and final flooring gives less than 1.07 cm error per axis; the vertical bound is smaller. One Cartesian endpoint is within sqrt(3)*1.07 cm <1.86 cm of the exact spherical endpoint.
- Two endpoints change a chord by less than 3.72 cm. Flooring a chord and subtracting 4 cm therefore cannot exceed the true spherical chord, which cannot exceed its minor great-circle arc. Summing included edges preserves the bound.

This is an engineering argument for the implemented constants, not an independent security audit. A machine-readable bound calculation and numerical regressions accompany it. Near-threshold false negatives are expected. Quantizing a GPX to E7 can change distance in either direction; report that separately rather than asserting a bound on arbitrary original decimals.

## Longer traces and composition
Break a sequence into overlapping chunks: points 0..15, 15..30, etc. Pad only the last chunk with copies of its last point. Each edge occurs once. Reset the duplicated first point's segment flag to 1; retain all subsequent original flags. Padding contributes zero. Hash each boundary from the same secret activity salt, the E7 coordinates, and a separate domain tag. Adjacent public hashes must match. Subject to Poseidon binding, this ties chunk boundaries to equal private coordinates.

The verifier checks every proof, adjacent endpoint links, the sum of public chunk thresholds against a positive aggregate goal, canonical input encodings, the verification key digest, and an optional independently supplied manifest digest. The manifest digest commits to ordered public claims. Without an independently known expected digest, a valid packet proves existence of the submitted trace, not that it is a previously specified activity. Even an externally published digest provides consistency, not sensor authenticity. Repeated loops in a submitted record remain valid distance and are not evidence of physical travel.

Chunking trades a small reusable proving circuit for multiple proofs and additional leakage. It is not recursive proof aggregation or a single succinct proof for the entire trace.

## Threat model and exclusions
The prover may choose all samples and attempt to alter hints, flags, claims, proof data or ordering. The verifier should accept only the precise bounded integer relation and a consistently linked packet under its trusted verification key. The verifier is curious about route coordinates. Assume the proof system, hash primitives and setup assumptions hold; generated circuit has not been audited.

The system does not authenticate GPS sensors, timestamps, ownership, physical movement, GPS-file bytes, elevation, ellipsoidal geodesics, or a race route/time. XML parsing and rounding to E7 remain outside the proof, but the E7-to-Cartesian conversion is now inside it. A proof can be valid for a fabricated trace.

## Disclosure
No literal latitude/longitude, start address, exact distance or salt appears in a verifier packet. The verifier sees the total goal, per-chunk thresholds, chunk count, fixed slot capacity, salted trace commitments and endpoint links. This reveals a point-count bucket, a partial distance profile and which boundaries match; it can link repeated packets when salt/commitments are reused. Repeated thresholds may narrow true distance. Network metadata, side channels and application access controls are outside this prototype. Do not claim zero total information leakage.

## Setup
Public parameter URLs from the pinned snarkjs README returned HTTP 403 during this run. A local phase-1 and single-party circuit-specific setup was therefore generated for demonstration. These are development keys, not deployment-ready parameters. Setup and compilation are excluded from online proof times and reported separately.

## 2,000-point input policy
The linked-packet preparer now accepts up to 2,000 supplied samples; shared policy is `zk/gps/limits.json`. This needs 134 unchanged 16-slot proofs because each subsequent chunk adds 15 new points. The public verifier and recorder signer reject more than 134 chunks. Without a public authenticated unpadded count, a verifier learns only the capacity bucket; it cannot distinguish 2,000 unpadded points from other lengths fitting those 134 chunks (up to 2,011 distinct positions). No new circuit, proving key, arithmetic bounds or setup ceremony is introduced by raising this outer packet limit. Historical experiments through 1,000 points remain valid.
