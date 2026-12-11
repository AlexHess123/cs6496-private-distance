# Privacy-Preserving GPS Distance Verification Using Zero-Knowledge Proofs

CS 6496 · Alex Hess · Professor Pratik Soni. December 10 final report revision.

**Goal:** prove that a private, supplied GPS-coordinate trace meets a distance threshold without sending its route to the verifier.

## 2,000-point input support

The GPX preparer accepts up to 2,000 points, with no silent truncation. Public verification and optional recorder signing allow up to 134 linked 16-slot proofs. The circuit and setup keys are unchanged. Input policy is shared in `zk/gps/limits.json`; the public packet discloses a capacity bucket rather than an exact unpadded sample count. Three 2,000-point trials verified: median proving 231.92 s, verification 998.3 ms, packet 130.73 KiB. Nine full-size recorder integration checks passed. See [SUPPORT_2000_POINTS.md](SUPPORT_2000_POINTS.md) for commands and measured limits.

## December 3: same-trace sampling evaluation

The explicit experiment in `zk/gps/downsampling.py` preserves segment endpoints while keeping every first/fifth/tenth point. `zk/gps/run-downsampling.mjs` performs three sequential proof trials per variant. All six workloads completed with three verified trials each; only completed files in `results/2026-12-03/` support timing claims. See [PROGRESS-2026-12-03.md](PROGRESS-2026-12-03.md) for the measured table and interpretation. [PROJECT_EXPLANATION.md](PROJECT_EXPLANATION.md) gives the simple project explanation; [FINAL_PRESENTATION.md](FINAL_PRESENTATION.md) is the revised final-talk content and honest course reflection. A new 15-slide final deck is saved in Spaces. See `slides/FINAL_DECK_LOCATION.json` and [the timing and speaker guide](slides/FINAL_PRESENTATION_TIMING.md). The presentation targets 14 minutes; its actual rehearsal duration is not yet measured.

## December 2: recording-signature extension

A separate trusted-recorder prototype now binds signed recording commitments to distance proofs. Run `AUTHENTICATED_DEMO.command`; see [RECORDING_AUTHENTICATION.md](RECORDING_AUTHENTICATION.md). It demonstrates signer authentication, not genuine physical movement or GPS hardware authentication. Seventeen checks passed. The December 1 benchmark files describe the original distance-proof path; the revised paper discusses the signing extension separately and does not claim an attestation-overhead benchmark. [SETUP_CEREMONY.md](SETUP_CEREMONY.md) records the checked development setup and remaining independent-ceremony work.

## What changed
The November prototype proved distances over Cartesian coordinates converted outside the proof. The new `zk/gps/` circuit commits to latitude/longitude integers and checks their fixed-point spherical conversion **inside** the proof. Longer traces use linked 16-slot proofs. This is not one recursively aggregated proof.

GPX parsing and rounding to E7 degrees still happen outside the proof. The precise proved object is the committed E7 trace, not the original XML file or physical travel. Fabricated GPS samples can pass. The setup and circuit remain research/development artifacts, not an audited system.

## Start here
- `DEMO.command`: calculator plus public verification of a checked-GPS proof packet.
- [REPRODUCE.md](REPRODUCE.md): commands, dependencies and setup/measurement boundaries.
- [DESIGN.md](DESIGN.md): exact relation, conversion-error argument, threat model and leakage.
- `results/2026-12-01/`: raw, actually measured December results and test records. A result file appears only after its completed checks; partial files are not completed benchmarks.
- `verifier_bundle_gps/`: public proofs, claims and verification key. No private trace or witness is needed for verification.
- `paper/CS6496-Workshop-Report-Alex-Hess.pdf`: IEEE/compsoc report with explicit AI attribution. Source: `paper/report-draft.tex`.
- [COURSE_REQUIREMENTS.md](COURSE_REQUIREMENTS.md): current Canvas requirements verified December 1.

## Quick commands

```sh
npm ci --ignore-scripts
python3 -m unittest discover -s tests -v
node zk/gps/verify-packet.mjs verifier_bundle_gps/points100-packet.json verifier_bundle_gps/verification_key.json
node zk/gps/packet-tests.mjs
```

The Mac's available Node is `/Users/alexhess/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node`; use that path if `node` is absent from PATH. The Python baseline needs only the standard library.

## Proof meaning and disclosure
The circuit checks bounds on private E7 coordinates, a salted Poseidon trace commitment, a deterministic Q40 Taylor conversion to spherical Cartesian centimetres, constrained floor-square-root distances, recording-segment flags and a conservative threshold. Subtracting 4 cm per included edge covers the conversion/flooring bound for these constants. This can reject a real trace near the goal; the guarantee applies to E7 samples on a sphere, not arbitrary GPX decimals or an athlete's true path.

Each chunk publicly exposes its threshold, commitment and two salted endpoint hashes. Adjacent hashes link equal private boundary coordinates. The packet exposes chunk count, a point-count bucket, per-chunk thresholds and linking patterns. It omits literal coordinates, salt and exact total distance. Repeated threshold queries and reused salts/commitments can reveal more. The verifier checks a trusted key, all proofs, links and the sum of thresholds. An independently known manifest digest is needed to bind to a previously specified activity; a digest shipped alongside an untrusted packet does not authenticate it.

## Evaluation boundaries
Synthetic meridian/circle traces have known construction. A separate public upstream GPX test fixture is pinned with provenance and Apache license; its recording authenticity has not been established. Three sequential trials per measured workload retain the first run; initialization, compilation and setup are excluded from online timings. Witness, commitment, proving and verification costs are separate. Packet/proof sizes are JSON bytes. Lifetime process RSS is not a per-proof memory benchmark.

The old November results and verifier bundle remain for comparison. Do not use the old two-public-input Cartesian proof as evidence that the new GPS conversion is checked. `README-2026-11-09.md` records the historical implementation.

## What is excluded
Sensor authentication, timestamps, race route/time verification, elevation, ellipsoidal geodesics, network metadata, mobile performance and audited production setup. No claim of first invention or consumer-app adoption is made.

## Sources
SecureRun studies private activity summaries with Wi-Fi witnesses: https://research.google/pubs/securerun-cheat-proof-and-private-summaries-for-location-based-activities/ . ZKLP studies private membership/proximity with floating-point circuits: https://arxiv.org/abs/2404.14983 . Vehicle ZK-PoL studies location-policy compliance: https://arxiv.org/abs/2506.16812 . Toolchain: https://github.com/iden3/snarkjs and https://github.com/iden3/circomlib . Public GPX provenance is in `samples/public/provenance.json`.

AI assistance is documented in `AI_ASSISTANCE.md`. Alex must review, understand and meaningfully contribute before submitting. No course submission or public publication has been performed.

## Personal recording evaluation

The December 8 Runkeeper walk export has 62 points over 14 minutes. All three one-kilometre proof packets verified (median proving 9.18 s, verification 38.9 ms, compact JSON 5.11 KiB). The 27 expected test outcomes include acceptance of replay before expiry, documenting missing replay protection. See `results/2026-12-08-walk/` and [WALK_REPRODUCTION.md](WALK_REPRODUCTION.md). Raw personal recordings, salts, witnesses and private keys are excluded from distribution.
