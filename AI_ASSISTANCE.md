# AI assistance and review

Codex assisted with implementation, tests, experiments, documentation and presentation drafting on November 9, 2026. Claude was used for an independent design critique in the Claude desktop app: [private conversation retained locally] . A separate Codex review also checked circuit ranges and approximation assumptions. These are AI reviews, not a security audit.

Claude's useful recommendations included committing to coordinates and segment flags, checking integer ranges and square-root hints, preserving segment gaps, avoiding exact-distance disclosure, and explicitly separating data authenticity from computation correctness. We checked these recommendations and implemented salted Poseidon binding, range constraints, conservative chord calculations and negative tests. We did not treat every suggestion as correct: equality at the distance threshold should pass for the exact statement, and witness hints can be constrained indirectly.

Alex should review the source and be able to explain it before presenting. Describe this as AI-assisted work started today, not weeks of independently authored implementation. Follow the course's citation and quotation requirements for any AI material included in submitted writing.

## December 1 extension
Codex generated the checked latitude/longitude conversion, linked-chunk construction, new tests and benchmark scripts, accuracy analysis, reproduction notes and report draft. It inspected the current Canvas requirements and allowed AI-use policy. Claude's review was the earlier November review; no new Claude audit of this extension is claimed. Alex reported no additional professor feedback. Personal review, conclusions about learning and the description of independently completed work must come from Alex; do not assume they have occurred.

## December 2 extension
Codex implemented an Ed25519 recording-attestation prototype, separate authenticated verifier, 17 verification tests and ceremony handoff documentation. The signer is simulated on the same machine; no sensor or hardware integration, independent setup ceremony or additional Claude audit occurred. Alex must review this extension and its trust assumptions before presenting it.

## December 3 extension
Codex generated the explicit same-trace downsampling experiment, sampling tests, measured-run orchestration and revised report/outline prose. Alex selected the ZK correctness-versus-physical-authenticity distinction as the course concept understood best. No additional personal code review or independently authored implementation is inferred from that answer.

## 2,000-point extension
At Alex's request, Codex extended the outer input/chunk limits, added shared limit configuration and boundary tests, and ran the larger benchmark. The 16-slot circuit and setup keys are unchanged. No independent sensor authentication, deployment ceremony or external audit is inferred from this change.

## Final presentation drafting
Codex created a 15-slide final deck and time targets using the supplied private-ML presentation as a visual reference. It generated editable diagrams, tables, a sampling chart and AI-assisted speaker scripts. The target is 14 minutes; no personal rehearsal is claimed. Alex must review, understand and apply the course rules to retained AI-generated prose before presenting.

## December 8 personal recording and December 10 report
Alex recorded and exported the Runkeeper walk, requested evaluation and presentation updates, and practiced explaining the construction and limitations. Codex generated the walk experiment and test scripts, ran the measurements, prepared result screenshots and slides, and updated the final paper and reproduction package. The report marks retained AI-assisted narrative as quotations and cites the tools. No independent circuit audit or independently authored implementation is claimed. The personal GPX, salts, private witnesses and signing material are withheld.
