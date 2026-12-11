# Supporting 2,000 GPS points

## What changed
The outer GPX preparer now accepts up to 2,000 input points. JavaScript packet verification, benchmark preparation and recorder signing now permit up to 134 chunks. Python and JavaScript derive their limits from the same JSON policy. The original 16-point circuit and its proving/verification keys are unchanged.

A sample count does not correspond to a fixed running distance. The evaluated 2,000-point fixture is a synthetic six-kilometre meridian, not a recording of a real run. It claims a five-kilometre threshold.

At exactly one point per second with no gaps, 2,000 points span 1,999 seconds: 33 minutes 19 seconds. Actual watch sampling policies vary, so use the exported file's point count rather than assuming this duration.

## The math
Two thousand points contain 1,999 consecutive edges if they belong to one continuous segment. A chunk holds 16 points and covers 15 edges. Adjacent chunks share one endpoint, so the proof count is:

ceil((2000 - 1) / (16 - 1)) = ceil(1999 / 15) = 134.

The first 133 chunks cover 1,995 edges; the last chunk covers the remaining four original edges using five real points. Eleven additional slots repeat the endpoint. These repeated zero-length edges add no distance.

For this straight synthetic fixture, the spherical reference is approximately 6,000 m and the conservative circuit lower value is 5,920.03 m. It still satisfies the five-kilometre claim. Four centimetres times 1,999 included edges equals 79.96 m of safety subtraction, explaining most of the shortfall. This deduction is a numerical design choice, not measured GPS sensor error.

## Bounds and privacy
The preparer rejects 2,001 points without truncating or automatically downsampling. The public verifier enforces a maximum of 134 chunks. Because the final real point is padded privately and no authenticated original count is exposed, 134 chunks can encode up to 2,011 distinct sample positions; the proof does not establish an exact unpadded count of 2,000.

## Running a recording
Use the existing commands from REPRODUCE.md with a GPX track containing at most 2,000 points. The goal is in centimetres: 500,000 cm means 5 km. Proving computes from a supplied file, not live GPS or authenticated physical motion.

```sh
python3 zk/gps/prepare_chunks.py YOUR_RECORDING.gpx --threshold-cm 500000 --output zk/gps/build/16/activity2000.json
node zk/gps/benchmark.mjs zk/gps/build/16/activity2000.json points2000 1 results/local-recording
node zk/gps/verify-packet.mjs verifier_bundle_gps/points2000-packet.json verifier_bundle_gps/verification_key.json
```

These example paths overwrite the local activity2000/points2000 artifacts. Use another safe result label and input filename if you want to preserve the supplied synthetic demonstration. A personal-run benchmark can expose its filename, claimed threshold and proof metadata in results; keep personal files separate from the reproducibility package. Private coordinates/witnesses are prepared under the ignored build directory.

## Verification
The Python suite has 36 passing tests, including 2,000-point shared endpoints, final padding and edge coverage, and rejection of the 2,001st point. JavaScript limit checks validate the shared configuration and reject oversized packets/signing requests. The existing 12 negative packet checks still pass. All three 134-proof benchmark trials completed and verified. A fresh process independently verified the final packet. Nine full-size recorder integration checks passed, including valid source commitments and rejection of missing/reordered/changed chunks. The signing test uses the private salt from the locally retained last witness; it must run after this benchmark and before another job overwrites benchmark.wtns.

## Measured result
On the Apple M3 Pro, three sequential trials gave median proof generation 231.92 seconds (3 minutes 51.92 seconds), median full-packet verification 998.3 milliseconds, and median compact JSON packet size 130.73 KiB. Proving ranged from 230.15 to 232.13 seconds. Witness preparation was measured separately (median 9.17 seconds), so proving time is not full end-to-end elapsed time. Initialization, setup and signatures are excluded. See results/2026-12-03/points2000-benchmark.json for raw trials.

To verify the full-size public signed demonstration while its one-hour attestation is valid:

```sh
node zk/gps/verify-authenticated.mjs verifier_bundle_gps/points2000-packet.json verifier_bundle_gps/authenticated-2000-demo/attestation.json verifier_bundle_gps/authenticated-2000-demo/recorder-public.pem verifier_bundle_gps/authenticated-2000-demo/policy.json
```

The demo key is independently configured only within this local test; it is not an endorsement from a real device or race operator. Regenerating the benchmark and running zk/gps/attestation2000-tests.mjs creates a fresh synthetic demo envelope.
