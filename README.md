# Private GPS Distance Verification

Prove that a GPS recording covers a distance goal, such as 5 km, without showing anyone the route.

Sharing a run usually means sharing where you live and when you're out. This research prototype uses zero-knowledge proofs (Circom circuits with snarkjs Groth16) so that a verifier learns that the goal was met, but never receives the coordinates.

![Left: a GPS route that stays with the athlete. Right: the goal, chunk count and hashes that the verifier receives, with the result "goal met".](docs/overview.svg)

*Example values from the saved proof for a [public sample recording](samples/public/provenance.json). Only the longest section of its route is drawn, rotated to fit.*

> **What it does not prove:** that the recording is genuine, or that a person ran it. The proof covers the arithmetic on whatever GPS data it is given. The keys come from a development setup and nothing here has had an independent security audit. See the [threat model](DESIGN.md).

Alex Hess, University of Utah. Started as a CS 6496 final project, Fall 2026. [Read the report (PDF)](paper/CS6496-Workshop-Report-Alex-Hess.pdf).

## Try it

You need Python 3.10+ and Node 18+. If you use nvm, run `nvm use` first.

```sh
git clone https://github.com/AlexHess123/cs6496-private-distance.git
cd cs6496-private-distance
npm ci --ignore-scripts
npm run verify   # check a saved proof packet
npm test         # Python tests, packet tampering tests, wave-policy checks
```

`npm run verify` should print `PUBLIC GPS DISTANCE PROOFS VERIFIED`. `npm test` rewrites `results/2026-12-01/gps-packet-tests.json`, so expect that file to show as modified.

Generating new proofs requires compiling the circuit and creating local keys, which can take many minutes. Follow the [reproduction guide](REPRODUCE.md). New keys will not verify the saved packets.

## How it works

1. **Prepare.** The GPX file is read locally. Coordinates are rounded and split into linked chunks of 16 points.
2. **Commit.** Each chunk is bound to a salted Poseidon hash. Adjacent chunks share an endpoint hash, so they can't be swapped or reordered.
3. **Prove.** The circuit converts coordinates to positions on a sphere and adds up the distance, deducting 4 cm per step so rounding can't inflate the total.
4. **Verify.** The verifier checks every proof, the links between chunks, and that the chunk goals add up to the claimed distance.

The verifier still sees the goal, the number of chunks and each chunk's threshold. [DESIGN.md](DESIGN.md) covers what that leaks.

## Results

Apple M3 Pro, three sequential trials each. Proving times exclude setup, initialization, commitment preparation and witness generation.

| Workload | Points | Proofs | Median proving | Median verification | Packet size |
| --- | ---: | ---: | ---: | ---: | ---: |
| Synthetic 6 km recording, 5 km goal | 2,000 | 134 | 231.92 s | 998.3 ms | 130.73 KiB |
| Real 14-minute walk, 1 km goal | 62 | 5 | 9.18 s | 38.9 ms | 5.11 KiB |

The walk measured 1,194.04 m from its recorded points, and the prover credited 1,191.30 m. Neither is an independently measured distance. All 27 walk tests gave the expected outcome, including one that accepts a replayed proof before its approval expires: that pipeline has no complete replay protection.

Raw data: [baseline](results/2026-12-01/), [sampling and 2,000 points](results/2026-12-03/), [walk](results/2026-12-08-walk/), [follow-up measurements](results/2026-12-14-followup/).

## Since the report

Later work adds adaptive sampling, proofs generated in stages during an activity, speed and time-gap rules in a separate circuit, and an iPhone recorder that signs recordings with the Secure Enclave. The recorder builds but **has not been tested on a physical iPhone**.

The stricter 30-second gap rule credits only about 886 m of the same walk, so it rejects the 1 km claim that the original circuit accepts. [FIELD.md](FIELD.md) has setup steps and open issues.

## Repository layout

| Path | Contents |
| --- | --- |
| `zk/gps/` | Circuits, GPX preparation, proving, verification and benchmarks |
| `zk/` (top level) | Earlier 16-point proof of concept |
| `field/`, `ios/` | Signed-recording importer and iPhone recorder |
| `tests/` | Python and Node tests |
| `samples/` | Synthetic GPX files and one public fixture |
| `verifier_bundle_gps/` | Saved proof packets and their verification key |
| `results/`, `paper/` | Measurements, report and LaTeX source |

## More documentation

- [Recording authentication and remaining trust](RECORDING_AUTHENTICATION.md)
- [Development setup limitations](SETUP_CEREMONY.md)
- [2,000-point support](SUPPORT_2000_POINTS.md)
- [Reproducing the walk with your own recording](WALK_REPRODUCTION.md)
- [Contributions and AI assistance](AI_ASSISTANCE.md)

## Data and provenance

My walk's GPS route, salts, witnesses and private keys are not in this repository. The GPX files here are synthetic or public.

The report's code and results are at commit [`f29e2f4`](https://github.com/AlexHess123/cs6496-private-distance/tree/f29e2f42099693becaeb2592e48f08f5803beb31). `SOURCE_MANIFEST.json` lists file hashes for the submitted package and does not match files changed since.

## License

Copyright © 2026 Alex Hess. The project's code is licensed under [GPL-3.0](LICENSE). Two bundled third-party files keep their own licenses: `samples/public/cerknicko-jezero.gpx` ([Apache 2.0](samples/public/LICENSE-gpxpy.txt)), along with the sampled copies made from it, and `paper/IEEEtran.cls` (LaTeX Project Public License).
