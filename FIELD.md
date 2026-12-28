# Field test guide

Experimental follow-up, separate from the course submission. The phone captures and signs. Your trusted Mac sees the private file, generates Groth16 proofs and verifies them locally. No upload service or live phone-to-organizer connection is enabled. Only use this workflow for a recording you control.

## Build and verify

Run from this branch's root with Python 3.11+, Node 22+ and npm. The original report's keys cannot verify the field circuit. Build fresh development keys once. Rebuilding changes keys and invalidates outstanding sessions. Setup can take many minutes.

```sh
npm ci --ignore-scripts
python3 zk/gps/build_timed.py --field
python3 -m unittest discover -s tests
node tests/wave-policy.mjs
node zk/gps/timed-tests.mjs --field
node tests/phone.mjs
node zk/gps/waves.mjs samples/synthetic_6km_1000points.gpx 500000 0 adaptive --field --summary
```

Use the field profile explicitly. The default replay remains the earlier research mode. To run the historical timed profile, build with python3 zk/gps/build_timed.py without --field. Keep all private files outside the checkout.

## Collect a recording

1. Open ios/Recorder.xcodeproj in Xcode. Choose your signing team and a unique bundle identifier. Connect an iPhone, select it and run Recorder. Hardware signing requires a physical device. There is no software fallback in the app.
2. Copy the entire fingerprint from that phone by a trusted path. Check it on the phone itself. On the Mac, start a challenge with your chosen goal in centimeters. The example sets 350 m so a small measurement loss on a measured 400 m lap need not prevent a proof.

   ```sh
   node field/import.mjs start YOUR_64_CHARACTER_FINGERPRINT 35000
   ```

3. Paste the 32-character challenge into the phone. Allow precise location and motion. Tap Start again after granting permissions if prompted. Check that the fix counter increases before going out. Keep the app alive. The recorder spaces fixes by at least two seconds and stops at 2,000. No crash recovery is implemented. If signing fails, unlock and retry before closing.
4. Stop and sign. AirDrop the private .gpscapture file to your own Mac. It contains exact GPS data in readable form. Do not share it with a race organizer or commit it. The file is signed, not encrypted. Remove private exports after testing.
5. Within four hours of starting the challenge, check the file on the same Mac account. For a known measured course only, supply its actual length in meters as the final argument. Omit that argument for an unknown distance.

   ```sh
   node field/import.mjs check "$HOME/Downloads/REPLACE.gpscapture" 400
   ```

The optional calibration prints private metrics to stderr. Standard output reports the goal result, signature status and motion review. Exit 0 means sufficient credited distance, 2 means insufficient credit, and 1 means an error. Both completed decisions consume the challenge. The local state in ~/.private-distance-field must survive between runs. Keep the Mac and phone clocks synchronized. Use a fresh challenge for each attempt.

## Validation status and remaining work

| Step | Implemented here | Still needed |
|---|---|---|
| 1. Recording source | Secure Enclave P-256 signing, pinned public key, simulated-location flag check | Physical iPhone test and independent app/device attestation. A signature alone cannot establish sensor truth. |
| 2. Slow vehicles | Step cadence and pooled motion over observed 15–30 s intervals. Low cadence and motion trigger review. | Calibrate on consenting participants. Missing readings are inconclusive. The flag is advisory, and accompanied movement can fool it. |
| 3. Independent recorder | Separate iPhone capture and Mac import, time-limited single-use challenge and pinned field key | An organizer must independently trust or verify the phone-to-proof binding. The local signer for proof chunks remains simulated. |
| 4. Computation | Adaptive reduction with a maximum 30 s shortcut, batch verification and reusable circuit | On-phone proving, battery measurements and cryptographic proof aggregation remain open. |
| 5. Metadata | Single-batch summary omits chunk counts, timings and per-chunk thresholds from display | The internal verifier still sees them. Intermediate waves can expose exact credited distances. A summary is not a transferable proof. |
| 6. Lost distance | Compare full and reduced results to a measured reference using the optional argument or field/compare.py | Collect reference distances independently, including turns, stops and repeated trials. |
| 7. GPS outages | No credit across more than 30 s, segment breaks or discarded accuracy readings above 30 m | Motion is never converted to invented GPS distance. Long legitimate gaps cause undercounting. |
| 8. Audit | Second AI review, negative tests and fixes to wave rounding and save retry | Independent human review of constraints, setup, app, key enrollment and privacy before deployment. |
| 9. Device coverage | Synthetic phone fixture, Xcode simulator and unsigned device builds | Real devices, background lock tests and field trials. |
| 10. Circuit rules | Bind elapsed time to private points. Enforce nondecreasing time, positive time for credited movement, 25 mph cap and 30 s maximum for credited edges | Selection, motion, horizontal accuracy and rolling heuristics are local preprocessing. The circuit cannot certify omitted source points. |

The 25 mph limit applies to the floored chord before the safety deduction. The two speed heuristics are experimental. Pinned signatures and the challenge store are checked by the local importer, outside the circuit. A malicious Mac or an alternative prover can bypass these local controls. Do not rely on this for prizes or eligibility.

## Repeatable comparisons

```sh
python3 field/compare.py 6000=samples/synthetic_6km_1000points.gpx 3000=samples/synthetic_3km_500points.gpx
```

The synthetic 6 km fixture needed 67 full chunks versus 3 adaptive chunks. The synthetic 3 km fixture needed 34 versus 2. Counts come from preparation. The adaptive 5 km goal on the 6 km fixture was also proved and verified. The fixtures are simple and these savings are not estimates of phone speed or performance on arbitrary routes.

Run at least three repeats of a measured lap and a multi-lap course on each test device. Record only aggregate error, missed goals, motion coverage, wall time, battery change and device model. Keep raw route files private. Test poor reception and locked-screen use separately. A submission with missing motion must never be described as proof of running.
