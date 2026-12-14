"""Property tests: window bounds, cert matching, fraud and fault verdicts."""
from __future__ import annotations

import unittest

from midcircuit_fraudproofs import (
    Certificate,
    Challenge,
    DisputeGame,
    FraudproofError,
    MidCircuitClaim,
    Verdict,
    assertion_digest,
)


def claim(ion="ion-1", outcome=1, producer="p") -> MidCircuitClaim:
    return MidCircuitClaim(f"c-{ion}", producer, ion, outcome, 0.0, "block-1")


def cert(ion, outcome) -> Certificate:
    return Certificate(ion, outcome, "cm", "bc", "cal")


def game(ion="ion-1", outcome=1, challenge_window=10.0, response_window=10.0) -> DisputeGame:
    return DisputeGame(claim(ion, outcome), challenge_window, response_window)


def challenge(claim_id="c-ion-1", alleged=0) -> Challenge:
    return Challenge("challenger", assertion_digest("challenger", claim_id, alleged))


class TestUnchallenged(unittest.TestCase):
    def test_no_challenge_claim_stands(self):
        g = game()
        self.assertEqual(g.resolve(10.0), Verdict.UNCHALLENGED)

    def test_resolve_during_open_window_refused(self):
        g = game()
        with self.assertRaises(FraudproofError):
            g.resolve(5.0)

    def test_claim_time_in_window_is_still_open(self):
        g = game()
        with self.assertRaises(FraudproofError):
            g.resolve(0.0)


class TestChallenge(unittest.TestCase):
    def test_challenge_in_window_accepted(self):
        g = game()
        g.challenge_with(challenge(), 5.0)
        self.assertIsNotNone(g.challenge)

    def test_late_challenge_refused(self):
        g = game()
        with self.assertRaises(FraudproofError):
            g.challenge_with(challenge(), 11.0)

    def test_double_challenge_refused(self):
        g = game()
        g.challenge_with(challenge(), 5.0)
        with self.assertRaises(FraudproofError):
            g.challenge_with(challenge(), 6.0)

    def test_anonymous_challenge_refused(self):
        with self.assertRaises(FraudproofError):
            Challenge("", "0" * 64)

    def test_bad_hash_refused(self):
        with self.assertRaises(FraudproofError):
            Challenge("challenger", "nothex")


class TestAnswer(unittest.TestCase):
    def test_matching_cert_validates(self):
        g = game()
        g.challenge_with(challenge(), 5.0)
        self.assertEqual(g.answer_with(cert("ion-1", 1), 8.0), Verdict.VALID)

    def test_mismatched_outcome_is_fraud(self):
        g = game()
        g.challenge_with(challenge(), 5.0)
        self.assertEqual(g.answer_with(cert("ion-1", 0), 8.0), Verdict.FRAUD_OUTCOME_MISMATCH)

    def test_mismatched_ion_is_fraud(self):
        g = game()
        g.challenge_with(challenge(), 5.0)
        self.assertEqual(g.answer_with(cert("ion-9", 1), 8.0), Verdict.FRAUD_OUTCOME_MISMATCH)

    def test_late_answer_is_fault(self):
        g = game()
        g.challenge_with(challenge(), 5.0)
        self.assertEqual(g.answer_with(cert("ion-1", 1), 20.0), Verdict.FAULT_LATE_RESPONSE)

    def test_answer_without_challenge_refused(self):
        g = game()
        with self.assertRaises(FraudproofError):
            g.answer_with(cert("ion-1", 1), 5.0)

    def test_resolved_fraud_persists(self):
        g = game()
        g.challenge_with(challenge(), 5.0)
        g.answer_with(cert("ion-1", 0), 8.0)
        self.assertEqual(g.resolve(100.0), Verdict.FRAUD_OUTCOME_MISMATCH)


class TestNoCertificate(unittest.TestCase):
    def test_silence_in_response_window_is_fault(self):
        g = game()
        g.challenge_with(challenge(), 5.0)
        self.assertEqual(g.resolve(20.0), Verdict.FAULT_NO_CERTIFICATE)

    def test_response_window_still_open_refused(self):
        g = game()
        g.challenge_with(challenge(), 5.0)
        with self.assertRaises(FraudproofError):
            g.resolve(10.0)


class TestAssertionDigest(unittest.TestCase):
    def test_binding(self):
        a = assertion_digest("c1", "claim", 0)
        self.assertNotEqual(a, assertion_digest("c2", "claim", 0))
        self.assertNotEqual(a, assertion_digest("c1", "claim", 1))
        self.assertNotEqual(a, assertion_digest("c1", "other", 0))
        self.assertEqual(a, assertion_digest("c1", "claim", 0))


if __name__ == "__main__":
    unittest.main()
