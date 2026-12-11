# Reproduction guide

Use the project root as the working directory. Python 3.10+ and Node 18+ are required; dependency versions are pinned. Node 24.22.3 was used for the December run. Default shell PATH on Alex's machine may not include Node; its absolute path is `/Users/alexhess/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node`.

## Quick public verification (no private GPS inputs)

After dependencies are installed:

```sh
node zk/gps/verify-packet.mjs verifier_bundle_gps/points100-packet.json verifier_bundle_gps/verification_key.json
node zk/gps/packet-tests.mjs
```

Success means the submitted linked proof relation verified under this development circuit key. It does not establish physical movement. For binding to a previously specified activity, pass the independently known manifest digest as the third CLI argument. Merely reading a digest from the same untrusted packet is not independent identity validation. The verification key itself must come from a trusted source.

## Tests and approximation

```sh
npm ci --ignore-scripts
python3 -m unittest discover -s tests -v
python3 zk/gps/accuracy.py
node zk/gps/negative-tests.mjs
```

Negative circuit tests need the compiled 16-slot circuit and a valid six-kilometre witness. They distinguish witness constraint rejection from cryptographic proof rejection. The tests that alter internal Cartesian or trigonometric witness values use `wtns.check` against the actual R1CS.

## Generate the checked-GPS circuit and local keys

```sh
python3 zk/gps/generate.py --points 16
mkdir -p zk/gps/build/16
node node_modules/circom2/cli.js zk/gps/gps16.circom --r1cs --wasm --sym -o zk/gps/build/16
node zk/gps/setup.mjs 16 17
```

This creates a single-machine phase-1 and circuit-specific setup if the parameter file is absent. It may take many minutes. The keys are development-only. Public parameter download/checksum support is in `fetch_ptau.py`, but the publisher URLs returned HTTP 403 during this run. Do not describe locally generated keys as a production ceremony. Do not reuse a partial or unverified ptau file after an interrupted setup.

## Private proving and benchmark

```sh
python3 zk/gps/prepare_chunks.py samples/synthetic_6km_100points.gpx --threshold-cm 500000 --output zk/gps/build/16/activity100.json
node zk/gps/benchmark.mjs zk/gps/build/16/activity100.json points100 3
```

Replace the GPX path to use another trace of up to 2,000 points. No silent downsampling occurs. The command rejects a positive aggregate goal greater than the conservative lower bound. Each proof covers 16 slots and adjoining chunks share one endpoint. A new random salt is used per activity/trial, shared only across that activity's chunks. The output packet excludes the private inputs and witness. Individual threshold allocations, count and endpoint links are public.

To reproduce the full synthetic sweep, prepare the 16, 100, 500 and 1,000-point six-kilometre files and run three trials per input. Use a one-kilometre threshold for the public `samples/public/cerknicko-jezero.gpx` fixture; its source commit, hash and Apache license are supplied. Its status as a public upstream test fixture does not establish recording authenticity.

## Paper

`paper/report-draft.tex` uses the unmodified IEEEtran class with `[conference,compsoc]`. Build with `tectonic paper/report-draft.tex --outdir paper`. The final dated PDF is `paper/CS6496-Workshop-Report-Alex-Hess.pdf`. The AI-use statement and quotation markers disclose generated prose; they do not imply an independent audit. The accompanying source package includes the generated tables and plot assets.

To prepare the circuit's six/three-kilometre constraint fixtures after compilation:

```sh
python3 zk/gps/prepare.py samples/synthetic_6km_16points.gpx --output zk/gps/build/16/six-base.json
python3 zk/gps/prepare.py samples/synthetic_3km_16points.gpx --output zk/gps/build/16/three-base.json
node zk/gps/commit.mjs zk/gps/build/16/six-base.json zk/gps/build/16/six.json
node zk/gps/build/16/gps16_js/generate_witness.js zk/gps/build/16/gps16_js/gps16.wasm zk/gps/build/16/six.json zk/gps/build/16/six.wtns
node zk/gps/negative-tests.mjs
python3 zk/gps/edge-fixtures.py
node zk/gps/edge-tests.mjs
```

For regenerating charts and the paper table after all benchmarks complete:

```sh
python3 summarize_results.py
python3 -m venv .venv-analysis
.venv-analysis/bin/pip install -r requirements-analysis.txt
.venv-analysis/bin/python plot_results.py
tectonic paper/report-draft.tex --outdir paper
```

The plotting dependencies are separate from the proof/calculator runtime. The paper build uses Tectonic 0.17.0 and the unmodified IEEEtran V1.8b class obtained from CTAN. The exact-decimal GPS preparer limits coordinate text to 64 characters and rounds source decimal values to E7 using half-even rounding.

## Same-trace sampling experiment (December 3)

```sh
python3 -m unittest discover -s tests -v
python3 zk/gps/downsampling.py
node zk/gps/run-downsampling.mjs
python3 summarize_downsampling.py
.venv-analysis/bin/python plot_downsampling.py
node zk/gps/check-downsampling-packets.mjs
tectonic paper/report-draft.tex --outdir paper
```

The runner performs six workloads sequentially, three trials per workload. It may take several minutes. Completed JSON summaries are written only after all trials for a workload verify; the summarizer refuses missing/incomplete workloads. Every variant retains the original segment endpoints. These are point-index strides, not guaranteed one-/five-/ten-second sampling intervals. References are spherical distances over the full E7 source trace, not physical ground truth. The new benchmark accepts an optional fourth argument for the result directory; its default preserves the December 1 command interface. The optional attestation mode remains separate and its time is not included in these measurements.


## 2,000-point extension
The reusable circuit remains 16 slots; no new circuit compilation or setup is required. Python and JavaScript share `zk/gps/limits.json`. The GPX preparer accepts at most 2,000 input samples and rejects a larger file rather than silently truncating it. The public packet verifier accepts at most 134 chunks. Since padding hides the exact final-chunk length, this is a chunk-count limit, not a proof that there were exactly 2,000 unpadded samples (134 chunks have room for 2,011 distinct sample positions).

```sh
python3 make_samples.py
python3 zk/gps/prepare_chunks.py samples/synthetic_6km_2000points.gpx --threshold-cm 500000 --output zk/gps/build/16/activity2000.json
node zk/gps/limit-tests.mjs
node zk/gps/benchmark.mjs zk/gps/build/16/activity2000.json points2000 3 results/2026-12-03
node zk/gps/verify-packet.mjs verifier_bundle_gps/points2000-packet.json verifier_bundle_gps/verification_key.json
```

Three trials are intentionally sequential. Do not run two benchmark jobs at once: their witness-file path is shared and concurrent jobs would contaminate timings. Historical December 1 and sampling results retain their original workloads and counts. The separately compiled monolithic circuit generator still limits its own capacity to 1,000; that is unrelated to the longer linked-packet input limit.

## Personal walk (December 8)

See [WALK_REPRODUCTION.md](WALK_REPRODUCTION.md). Historical aggregate results and observed test outcomes are included; raw private GPX data and salts are withheld. Use a replacement GPX to exercise the pipeline locally. Do not equate a replay of saved logs with fresh proof execution.

## Verifying supplied packets versus regenerating setup

The supplied verification key is for the historical development setup and checks supplied saved synthetic packets. A newly generated local setup has a different key. Keep historical and newly generated keys and packets separate. Never claim the single-machine development setup is a deployment ceremony.
