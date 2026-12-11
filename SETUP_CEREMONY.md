# Setup status and independent ceremony handoff

The existing benchmark keys remain development-only. On December 2, `snarkjs zkey verify` checked the proving key against the circuit and local phase-1 file and returned `ZKey Ok!`; see `results/2026-12-02/setup-consistency.log`. That is a consistency check, not evidence of independent contributors, secret erasure, or a security audit.

The published phase-1 download URL in pinned snarkjs 0.7.6 was retried December 2 and returned HTTP 403. No downloaded public ceremony parameters have been substituted. Do not remove the development warning or relabel the keys.

For a deployment-oriented ceremony, use the official workflow:
https://github.com/iden3/snarkjs#7-prepare-phase-2
https://github.com/iden3/snarkjs#13-contribute-to-the-phase-2-ceremony

1. Obtain the published power-17 (or larger) phase-1 file. Before using it, verify its full BLAKE2b checksum against the pinned snarkjs README and the publisher's authenticated source. The project's `fetch_ptau.py` performs checksum validation for its fixed download; it will deliberately refuse the existing different local file. Use a separate clean path rather than overwriting benchmark parameters.
2. Run `powersoftau verify` on that file and preserve the complete transcript/provenance.
3. Generate a new circuit-specific phase-2 initial key in a **separate** ceremony directory. Preserve the original benchmark directory and result metadata.
4. Have independently controlled participants contribute using their own environments and privately generated entropy. Copying several contributions through this same agent/computer is not independent participation. Contributor names alone prove nothing about independence.
5. Run `zkey verify` after contributions against the exact circuit and verified public phase-1 file. Preserve circuit hashes, parameter checksum, contribution transcripts and final key digest. Verification does not establish that anyone destroyed their toxic waste; the ceremony's trust assumption remains explicit.
6. Export and independently distribute/pin the resulting verification key. Generate fresh distance proofs and recorder attestations bound to that key digest. Re-run all valid/negative tests; old packets attest to the old key and must not be silently relabeled.

Illustrative commands, with paths replaced by the reviewed ceremony artifacts:

```sh
node node_modules/snarkjs/build/cli.cjs powersoftau verify ceremony/public17.ptau
node node_modules/snarkjs/build/cli.cjs groth16 setup zk/gps/build/16/gps16.r1cs ceremony/public17.ptau ceremony/initial.zkey
# Each independent participant runs its own contribution; supply private entropy interactively.
node node_modules/snarkjs/build/cli.cjs zkey contribute ceremony/initial.zkey ceremony/participant1.zkey --name=participant1
node node_modules/snarkjs/build/cli.cjs zkey verify zk/gps/build/16/gps16.r1cs ceremony/public17.ptau ceremony/participant1.zkey
node node_modules/snarkjs/build/cli.cjs zkey export verificationkey ceremony/participant1.zkey ceremony/verification_key.json
```

Independent participants, trusted recorder integration and an audit have not occurred. For the course, the honest description remains “development setup with checked consistency.”
