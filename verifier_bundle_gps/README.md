# Public checked-GPS verifier bundle

Each `*-packet.json` contains public proof objects and four public inputs per chunk. Coordinates, salt, original GPX and private witnesses are absent. `verification_key.json` is for the supplied 16-slot checked-GPS circuit. Trust its mapping to the intended source; this is a local development setup, not a deployment ceremony.

From the project root after `npm ci --ignore-scripts`:

```sh
node zk/gps/verify-packet.mjs verifier_bundle_gps/points100-packet.json verifier_bundle_gps/verification_key.json
```

Expected: `PUBLIC GPS DISTANCE PROOFS VERIFIED`.

The verifier checks all proofs, matching adjacent endpoint hashes, canonical public inputs, key digest, positive aggregate goal and the exact sum of chunk claims. The third argument may be an independently known manifest digest to require a previously specified activity. Receiving a digest inside the same packet does not authenticate it. Without an independently anchored activity commitment, this checks existence of the submitted trace.

These proofs check a conservative distance predicate on committed E7 coordinates. They do not authenticate physical movement, sensors, timestamps, activity ownership or the original XML file. Chunk count, per-chunk thresholds and matching salted boundaries are visible. Repeated thresholds and reused commitments can reveal additional information. The public upstream GPX example is a fixture with documented provenance, not an authenticated run.
