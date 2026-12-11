# Personal recording evaluation: reproduction boundaries

The reported December 8 walk is Alex's private Runkeeper GPX export: 62 points, 840 seconds, one segment. Full E7 spherical distance is 1194.04 m; conservative counted distance is 1191.30 m. Coordinates, salt, prepared private inputs, private signing keys and personal proof packets are withheld. Included summaries are historical evidence, not a substitute for rerunning the private trace.

## Quick checks without private data

From the project root, after `npm ci --ignore-scripts`:

```sh
python3 -m unittest discover -s tests -q
node zk/gps/verify-packet.mjs verifier_bundle_gps/points100-packet.json verifier_bundle_gps/verification_key.json
node zk/gps/packet-tests.mjs
```

## Fresh experiment with a replacement recording

Compile the 16-slot circuit and create local development keys using `REPRODUCE.md`. Put a replacement GPX of 2–2,000 points in a local private folder. Use a threshold below its conservative counted distance; an unsupported threshold should be rejected. For example:

```sh
mkdir -p private-runkeeper/replacement
python3 zk/gps/prepare_chunks.py /absolute/path/to/your-walk.gpx --threshold-cm 100000 --output private-runkeeper/replacement/walk.json
node zk/gps/benchmark.mjs private-runkeeper/replacement/walk.json replacement-walk 3 results/replacement-walk
```

The generic benchmark writes a public proof packet into `verifier_bundle_gps/`; keep it local if its public metadata is sensitive. Raw input JSON remains private. Three sequential trials are retained; proving excludes setup, initialization, commitment preparation, witness generation and signing. Verification covers all distance proofs and packet links. Do not run parallel benchmark jobs sharing the witness file. A replacement route will not reproduce Alex's exact timings or distances.

## Exact original walk rerun (only with the withheld recording)

The original historical scripts expect `private-runkeeper/2026-12-08/walk.gpx`; no upload is required. Run the preparation script below only on the original 62-point/840-second recording, since its expected boundary values are specific to that trace:

```sh
python3 zk/gps/prepare-original-walk-tests.py
node zk/gps/walk-benchmark.mjs private-runkeeper/2026-12-08/walk-1km.json walk-1km 3 results/2026-12-08-walk
node zk/gps/walk-benchmark.mjs private-runkeeper/2026-12-08/walk-stride1.json walk-stride1 3 results/2026-12-08-walk
node zk/gps/walk-benchmark.mjs private-runkeeper/2026-12-08/walk-stride2.json walk-stride2 3 results/2026-12-08-walk
node zk/gps/walk-benchmark.mjs private-runkeeper/2026-12-08/walk-stride5.json walk-stride5 3 results/2026-12-08-walk
node zk/gps/walk-benchmark.mjs private-runkeeper/2026-12-08/walk-stride10.json walk-stride10 3 results/2026-12-08-walk
node zk/gps/walk-tests.mjs
```

These scripts write results and overwrite local trial packets/salts; preserve historical evidence separately before rerunning. The one-kilometre workload is separate from the common 100-metre sampling workloads. None of the sampled stride-2/5/10 recordings supports the original 1 km goal.

## Evidence included

`inputs-and-preparation.json`: aggregate trace statistics and six preparation checks.
`walk-*-benchmark.json`: completed three-trial workloads (the later one-trial live demo is excluded).
`integration-checks.json`: 21 observed integration checks.
`test-cases.csv`: 27 combined preparation/integration outcomes.
`sampling-table.csv`: common-100-metre comparison.
`fresh-python-tests.log`, `fresh-verification.log`, and `fresh-integration.log`: captured local execution.

All 27 outcomes matched expectations, including repeated acceptance before approval expiry. The recorder is simulated on the same machine and does not authenticate physical movement. Test success is not a security audit.
