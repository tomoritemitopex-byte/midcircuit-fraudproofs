"""Honest claim stands; a liar is caught by their own certificate; a
claim with no certificate is treated as invention."""
from __future__ import annotations

from midcircuit_fraudproofs import (
    Certificate,
    Challenge,
    DisputeGame,
    MidCircuitClaim,
    Verdict,
    assertion_digest,
)


def claim(producer="producer", ion="ion-12", outcome=1) -> MidCircuitClaim:
    return MidCircuitClaim(f"c-{ion}", producer, ion, outcome, 0.0, "block-100")


def cert(ion, outcome) -> Certificate:
    return Certificate(
        ion_id=ion, outcome=outcome, commitment="c0ffee", beacon="b-77",
        calibration_hash="cal-9",
    )


def main() -> None:
    game = DisputeGame(claim(), challenge_window=10.0, response_window=10.0)
    print(f"no challenger by t=10: {game.resolve(10.0)}")

    game = DisputeGame(claim(), challenge_window=10.0, response_window=10.0)
    ch = Challenge("challenger", assertion_digest("challenger", "c-ion-12", 0))
    game.challenge_with(ch, 5.0)
    print(f"challenged: assertion hash {ch.assertion_hash[:12]}… (assertion hidden until answer)")
    print(f"certificate agrees: {game.answer_with(cert('ion-12', 1), 8.0)}")

    game = DisputeGame(claim(ion='ion-13'), challenge_window=10.0, response_window=10.0)
    game.challenge_with(Challenge("challenger", assertion_digest("challenger", "c-ion-13", 0)), 5.0)
    print(f"claimed |1⟩, certificate says |0⟩: {game.answer_with(cert('ion-13', 0), 8.0)}")

    game = DisputeGame(claim(ion='ion-14'), challenge_window=10.0, response_window=10.0)
    game.challenge_with(Challenge("challenger", assertion_digest("challenger", "c-ion-14", 0)), 5.0)
    print(f"no certificate ever: {game.resolve(20.0)}  <- invention, treated as fraud")


if __name__ == "__main__":
    main()
