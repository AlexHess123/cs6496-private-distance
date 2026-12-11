# Trusted-recorder prototype — December 2

## Explain it simply
“The recorder signs a hidden fingerprint of the activity. My system then proves the distance from that same activity, without showing the route to the verifier.”

The signature establishes approval by a verifier-trusted signing key. It does not itself establish genuine GPS measurements, actual running, device integrity, ownership, or resistance to GPS spoofing. In this demonstration the recorder receives synthetic samples and runs on the same computer as the prover. It is a simulated trust boundary, not an independently trusted device.

## Implemented flow
1. A recorder receives latitude/longitude samples and recording-segment flags through its trusted ingestion path. In the prototype this is an in-memory function supplied a test fixture. A deployed recorder must not accept arbitrary athlete-uploaded data as authentic.
2. The recorder chooses a fresh activity salt and recomputes every Poseidon chunk commitment and endpoint link from the samples. It signs the ordered complete list using Ed25519. The demo orchestrator chooses the random salt; it is never disclosed to the verifier.
3. The signing envelope includes activity ID, verifier audience, verifier-issued challenge, issuance/expiry times and the circuit verification-key digest. The signing key must stay outside the athlete-controlled prover in a deployment. No private signing key is saved by the demo.
4. The prover generates the existing distance proof packet over those committed samples.
5. The verifier checks an independently trusted recorder public key, expected activity ID/audience/challenge, expiry, required minimum goal, exact ordered commitments/links, and every distance proof. It rejects missing or mismatched attestations. This is a separate opt-in verifier; the original mathematical verifier still accepts unattested proofs by design.

Trusted inputs must come from verifier configuration, not the same untrusted upload as the proof. The bundled public key is only a demo key, not an endorsement from a real device or company.

## Run
From this project directory, with Node on PATH:

```sh
node zk/gps/attestation-tests.mjs
node zk/gps/verify-authenticated.mjs \
  verifier_bundle_gps/authenticated-demo/packet.json \
  verifier_bundle_gps/authenticated-demo/attestation.json \
  verifier_bundle_gps/authenticated-demo/recorder-public.pem \
  verifier_bundle_gps/authenticated-demo/policy.json
```

`AUTHENTICATED_DEMO.command` uses the available bundled Node automatically. The test creates a new proof, ephemeral signing key and one-hour attestation, runs 17 positive/negative checks, and saves only public artifacts. Regenerate after expiry. The CLI uses the actual clock, ignoring any test-time override in the policy file.

Tests cover a valid signed recording, unknown signer, changed signed metadata, future/expired issuance, wrong challenge/activity, missing distance requirement, insufficient goal, absent signature, altered commitment, a different mathematically valid recording, and a forged distance proof. Results: `results/2026-12-02/attestation-tests.json`.

## Security and privacy boundaries
- No stateful replay database is implemented. A service must atomically consume a verifier-issued challenge after successful acceptance to enforce one-time use; repeated calls before expiry currently succeed. Fresh random challenge generation alone does not prevent replay.
- The signed commitment list prevents dropping, reordering, appending or replacing chunks under the same attestation. The exact point count inside a final padded chunk is not authenticated separately.
- Issuance/expiry dates are signature-envelope metadata, not authenticated GPS sample timestamps. Race time is not proved.
- The signer sees the private recording and salt. The verifier sees commitments, links, activity ID, audience, challenge, issuance/expiry, signer identity and existing proof metadata. This provides route privacy from the verifier, not the signer. IDs and signed commitments are linkable; use fresh activity IDs and salts.
- Ed25519 verification occurs outside the circuit over public commitments. The existing in-circuit commitment checks bind those signatures to the distance computation; no new circuit or setup was needed.
- Existing December 1 performance measurements remain measurements of the original distance-proof path. No attestation-overhead benchmark is claimed.

## Recommendation for CS 6496
Present this as a tested trusted-recorder architecture with a simulated recorder. An independently controlled race service or recording device is a future integration. A normal phone app alone should not be described as hardware-authenticated or spoof-resistant.

The shared packet policy now permits up to 134 chunks from a prepared trace of at most 2,000 samples. The signature authenticates the ordered commitments/links, not an independently encoded exact unpadded sample count. The historical 17-case tests use a small trace. Nine additional full-size integration checks now verify the signed 134-proof synthetic packet and reject selected substitutions. These checks are not a separate signing-overhead benchmark.
