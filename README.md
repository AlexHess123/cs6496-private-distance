# Privacy-Preserving GPS Distance Verification

**Experimental branch** · [iPhone setup, measured runs, and remaining issues](FIELD.md) · [Original submission branch](https://github.com/AlexHess123/cs6496-private-distance/tree/main)

CS 6496 final project — Alex Hess, University of Utah, Fall 2026.

This research prototype proves that a supplied private GPS recording meets a distance goal without sending its raw coordinates to the verifier. It uses Circom and snarkjs Groth16 proofs, checked geographic conversion, salted commitments and linked 16-slot chunks.

**Scope:** the proof checks the supplied recording. It does not establish that GPS data is genuine or that a person physically ran or cycled. The recorder extension is simulated, the setup is for development, and the circuit has not undergone an independent security audit.

## Start here

- [Final workshop report](paper/CS6496-Workshop-Report-Alex-Hess.pdf) and [LaTeX source](paper/report-draft.tex).
- [Reproduction guide](REPRODUCE.md): dependencies, compilation, setup, tests and benchmark commands.
- [Construction and threat model](DESIGN.md).
- [Recorder approval and remaining trust](RECORDING_AUTHENTICATION.md).
- [Personal walk reproduction boundaries](WALK_REPRODUCTION.md).
- [Contributions and AI assistance](AI_ASSISTANCE.md).
- [Development setup limitations](SETUP_CEREMONY.md).

## Quick verification

Install Python 3.10+ and Node 18+, then run from the repository root:

```sh
npm ci --ignore-scripts
python3 -m unittest discover -s tests -q
node zk/gps/verify-packet.mjs verifier_bundle_gps/points100-packet.json verifier_bundle_gps/verification_key.json
node zk/gps/packet-tests.mjs
```

The Python suite contains 36 tests. The packet suite checks a valid packet and 12 rejection cases. These functional checks are not a security audit. Saved historical packets must use the supplied verification key; regenerating local setup creates a different key. Fresh proving requires the compilation and local development setup steps in the reproduction guide.

## Results

Measurements use an Apple M3 Pro and three sequential trials per workload. Proving times exclude setup, initialization, commitment preparation, witness generation and recorder signing.

| Workload | Points | Proofs | Median proving | Median verification | JSON packet |
| --- | ---: | ---: | ---: | ---: | ---: |
| Synthetic 6 km recording, 5 km goal | 2,000 | 134 | 231.92 s | 998.3 ms | 130.73 KiB |
| Personal walk recording, 1 km goal | 62 | 5 | 9.18 s | 38.9 ms | 5.11 KiB |

- [Baseline results](results/2026-12-01/), [sampling and 2,000-point results](results/2026-12-03/), and [personal walk results](results/2026-12-08-walk/).
- The walk has 62 points over 14 minutes, a full recorded E7 spherical distance of 1194.04 m, and a conservative counted distance of 1191.30 m. This is not physical ground truth.
- All 27 expected walk-test outcomes matched, including acceptance of replay before approval expiry. Replay protection remains unfinished.
- Downsampling reduced proving time but lost recorded distance; its effect depends on the route.
- [2,000-point support and limits](SUPPORT_2000_POINTS.md).

## Privacy and source availability

The repository includes synthetic/public GPX fixtures, public verification packets and aggregate personal-walk evidence. It excludes the personal GPX route, salts, private witnesses, private signing keys and ceremony secrets. Exact reproduction of the personal walk requires the withheld recording; replacement-recording instructions are provided.

The report cites commit `f29e2f42099693becaeb2592e48f08f5803beb31` as the source/results snapshot. The field branch adds a separate circuit and recorder after the original measurements. SOURCE_MANIFEST.json describes the original package on main, not this experimental branch. The repository includes a source manifest for the packaged artifacts; it is not an independent security attestation.
