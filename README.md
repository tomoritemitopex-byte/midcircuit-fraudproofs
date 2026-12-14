# midcircuit-fraudproofs

Rung 9 of the QCCD-native chain.

Mid-circuit measurement is the QCCD superpower: you read an ion out while
the computation keeps running. It is also the native fraud surface: whoever
ran the block can claim an ancilla read `|0⟩`, and nobody downstream can see
the ion anymore — it has already collapsed. In a classical chain you can
re-execute to check a claim. Here the state is gone. You cannot re-run the
ion. So claims are not trusted and not re-executed: they are **challenged,
and answered with the measurement certificate** (rung 1's shape).

## The rule

1. **Claims are cheap, challenges are cheaper, lies are expensive.** A
   producer posts `MidCircuitClaim(ion, outcome, measured_at)`. Anyone may
   challenge within the challenge window.
2. **A challenge commits before it speaks.** The challenge carries only a
   hash of the challenger's assertion. The assertion is revealed when the
   producer answers — so challenges cannot be copied from other challengers.
3. **The only valid answer is the certificate.** The producer must produce
   the rung-1 measurement certificate for that ion: `(commitment, outcome,
   beacon, calibration_hash, device_signature)`. The certificate's outcome
   and ion must match the claim.
4. **Verdicts:**
   - No challenge in the window → claim stands (`UNCHALLENGED`).
   - Certificate matches → claim stands (`VALID`).
   - Certificate disagrees with the claim → `FRAUD_OUTCOME_MISMATCH`. The
     block that carried the claim falls.
   - No certificate at all → `FAULT_NO_CERTIFICATE`. Same consequence. The
     producer claimed a measurement that left no proof. On this chain that
     is indistinguishable from invention, and treated the same way.
5. **Late answers lose.** A certificate arriving after the response window
   is `FAULT_LATE_RESPONSE`. The chain does not wait for hardware to catch
   up with someone's schedule.

## What it is not

- Not a re-execution engine. The ion is gone; nothing is re-run.
- Not a vote. One valid certificate decides; the machines in rungs 1–6
  already agree on what a certificate is.

## Five Machines scoreboard

| # | Machine | Status |
|---|---------|--------|
| 1 | Polyglot Router | N/A — stdlib Python only |
| 2 | Elm | N/A — no UI surface in this rung |
| 3 | Bend/Dafny/property tests | ✅ property tests: window bounds, cert matching, fraud and fault verdicts |
| 4 | TLA+ | N/A — claim/challenge/response is a bounded three-phase game; liveness covered by tests |
| 5 | Playwright + SOL gate | N/A — no browser surface |

## Demo

```
python -m midcircuit_fraudproofs
```

Walks an honest claim, a lying producer caught by their own certificate,
and a claim with no certificate at all.

## Status

**Pre-hardware.** Certificates in tests carry the `UNATTESTED`-style
placeholder signature; when rung 1 flips to real QPU readout, the verdict
logic inherits real certificates unchanged.
