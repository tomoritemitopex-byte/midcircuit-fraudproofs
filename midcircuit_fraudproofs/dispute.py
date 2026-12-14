"""Rung 9: mid-circuit claims are challenged and answered with the
measurement certificate. No re-execution — the ion is gone."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from enum import Enum


class Verdict(str, Enum):
    UNCHALLENGED = "UNCHALLENGED"
    VALID = "VALID"
    FRAUD_OUTCOME_MISMATCH = "FRAUD_OUTCOME_MISMATCH"
    FAULT_NO_CERTIFICATE = "FAULT_NO_CERTIFICATE"
    FAULT_LATE_RESPONSE = "FAULT_LATE_RESPONSE"


class FraudproofError(ValueError):
    pass


@dataclass(frozen=True)
class Certificate:
    """Duck-typed to proof-of-read's measurement certificate shape."""

    ion_id: str
    outcome: int
    commitment: str
    beacon: str
    calibration_hash: str
    device_signature: str = "UNATTESTED"


@dataclass(frozen=True)
class MidCircuitClaim:
    claim_id: str
    producer: str
    ion_id: str
    outcome: int
    measured_at: float
    block_ref: str


@dataclass(frozen=True)
class Challenge:
    challenger: str
    assertion_hash: str

    def __post_init__(self) -> None:
        if not self.challenger:
            raise FraudproofError("anonymous challenge")
        if len(self.assertion_hash) != 64:
            raise FraudproofError("assertion_hash must be sha256 hex")


def assertion_digest(challenger: str, claim_id: str, alleged_outcome: int) -> str:
    h = hashlib.sha256()
    h.update(challenger.encode())
    h.update(claim_id.encode())
    h.update(str(alleged_outcome).encode())
    return h.hexdigest()


@dataclass
class DisputeGame:
    claim: MidCircuitClaim
    challenge_window: float
    response_window: float
    challenge: Challenge | None = None
    certificate: Certificate | None = None
    _challenged_at: float | None = field(default=None, init=False)

    def challenge_with(self, challenge: Challenge, now: float) -> None:
        if now >= self.claim.measured_at + self.challenge_window:
            raise FraudproofError("challenge window closed")
        if self.challenge is not None:
            raise FraudproofError("already challenged")
        self.challenge = challenge
        self._challenged_at = now

    def answer_with(self, certificate: Certificate, now: float) -> Verdict:
        if self.challenge is None:
            raise FraudproofError("nothing to answer; no challenge posted")
        if now > self._challenged_at + self.response_window:
            return Verdict.FAULT_LATE_RESPONSE
        self.certificate = certificate
        return Verdict.VALID if self._cert_matches(certificate) else Verdict.FRAUD_OUTCOME_MISMATCH

    def resolve(self, now: float) -> Verdict:
        """Close the game at `now` and return the standing verdict."""
        if self.challenge is None:
            if now < self.claim.measured_at + self.challenge_window:
                raise FraudproofError("challenge window still open")
            return Verdict.UNCHALLENGED
        if self.certificate is None:
            if now <= self._challenged_at + self.response_window:
                raise FraudproofError("response window still open")
            return Verdict.FAULT_NO_CERTIFICATE
        return Verdict.VALID if self._cert_matches(self.certificate) else Verdict.FRAUD_OUTCOME_MISMATCH

    def _cert_matches(self, certificate: Certificate) -> bool:
        return (
            certificate.ion_id == self.claim.ion_id
            and certificate.outcome == self.claim.outcome
        )
