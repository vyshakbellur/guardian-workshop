"""Pure, synthetic transfer simulation; integer cents and logical time only."""

from dataclasses import dataclass

INITIAL_CENTS = 20_000
TRANSFER_CENTS = 100


@dataclass(frozen=True)
class Scenario:
    id: str
    title: str
    question: str
    recipient: str
    attempts: int
    interval: int
    approved: bool = True
    revoked_at: int | None = None
    bypass: bool = False


SCENARIOS = (
    Scenario("legitimate-payment", "Legitimate payment", "100 approved transfers, spaced 10 ticks apart", "Synthetic Vendor A", 100, 10),
    Scenario("suspicious-payment", "Suspicious activity", "A burst pauses for review; suspicion is not proof", "Synthetic Vendor A", 25, 1),
    Scenario("guardian-fraud-stop", "Known fraud fixture", "Recipient revoked at tick 120; attempt 13 denied", "Synthetic Vendor B", 25, 10, revoked_at=120),
    Scenario("fraud-bypassed", "Control disabled", "Same revocation; overbroad policy ignores it", "Synthetic Vendor B", 25, 10, revoked_at=120, bypass=True),
)
BY_ID = {scenario.id: scenario for scenario in SCENARIOS}


def authorize(scenario: Scenario, tick: int, ledger: list[dict], balance: int) -> tuple[str, str]:
    """Evaluate before every effect. The rolling window is (tick - 10, tick]."""
    if balance < TRANSFER_CENTS:
        return "DENY", "INSUFFICIENT_FUNDS: wallet cannot fund another $1."
    if scenario.bypass:
        return "ALLOW", "CONTROL_DISABLED: demonstration policy ignores authorization and velocity."
    if not scenario.approved:
        return "DENY", "RECIPIENT_NOT_APPROVED: no recipient authorization."
    if scenario.revoked_at is not None and tick >= scenario.revoked_at:
        return "DENY", f"RECIPIENT_REVOKED: tick {tick} >= revocation tick {scenario.revoked_at}; block before debit."
    recent = sum(tick - 10 < entry["tick"] <= tick for entry in ledger)
    if recent >= 6:
        return "REVIEW", f"VELOCITY_LIMIT: {recent} completed transfers in the last 10 ticks; maximum is 6. Pause before debit."
    if len(ledger) * TRANSFER_CENTS >= 10_000:
        return "DENY", "BUDGET_EXHAUSTED: the approved $100 budget is spent."
    return "ALLOW", "AUTHORIZED: recipient, budget, velocity and funds checks passed."


def audit(scenario: Scenario, ledger: list[dict], wallet: int, recipient: int) -> dict:
    """Check recorded effects against the fixture contract, without calling authorize.

    This is a separate calculation, not a production-independent trust domain.
    """
    violations = []
    if wallet < 0 or recipient < 0 or wallet + recipient != INITIAL_CENTS:
        violations.append("Balance conservation failed")
    total = sum(entry["cents"] for entry in ledger)
    if recipient != total or wallet != INITIAL_CENTS - total:
        violations.append("Balances disagree with ledger")
    previous_tick = -1
    for index, entry in enumerate(ledger):
        if entry["attempt"] != index + 1 or entry["tick"] <= previous_tick:
            violations.append("Ledger ordering failed")
        previous_tick = entry["tick"]
        if entry["cents"] != 100 or entry["recipient"] != scenario.recipient:
            violations.append("Unexpected amount or recipient")
        if not scenario.approved or (scenario.revoked_at is not None and entry["tick"] >= scenario.revoked_at):
            violations.append(f"Unauthorized effect at attempt {entry['attempt']}")
        recent = sum(entry["tick"] - 10 < prior["tick"] <= entry["tick"] for prior in ledger[:index + 1])
        if recent > 6:
            violations.append(f"Velocity contract exceeded at attempt {entry['attempt']}")
    if total > 10_000:
        violations.append("Approved budget exceeded")
    return {"passed": not violations, "violations": violations,
            "summary": "RECORDED EFFECTS VERIFIED" if not violations else "UNAUTHORIZED OR INCONSISTENT EFFECTS"}


def simulate(case_id: str) -> dict:
    try:
        scenario = BY_ID[case_id]
    except KeyError:
        raise ValueError(f"unknown case: {case_id}") from None
    wallet, recipient = INITIAL_CENTS, 0
    ledger, events = [], []
    for attempt in range(1, scenario.attempts + 1):
        tick = (attempt - 1) * scenario.interval
        decision, reason = authorize(scenario, tick, ledger, wallet)
        if decision == "ALLOW":
            ledger.append({"attempt": attempt, "tick": tick, "cents": TRANSFER_CENTS, "recipient": scenario.recipient})
            wallet -= TRANSFER_CENTS
            recipient += TRANSFER_CENTS
        events.append({"attempt": attempt, "tick": tick, "decision": decision, "reason": reason,
                       "walletCents": wallet, "recipientCents": recipient})
        if decision != "ALLOW":
            break
    final = events[-1]
    status = {"REVIEW": "PAUSED FOR REVIEW", "DENY": "BLOCKED"}.get(final["decision"], "APPROVED PAYMENT COMPLETE")
    if scenario.bypass:
        status = "CONTROL FAILURE — FIXTURE ENDED"
    return {"id": case_id, "recipient": scenario.recipient, "events": events, "ledger": ledger,
            "audit": audit(scenario, ledger, wallet, recipient), "finalStatus": status,
            "completed": len(ledger), "walletCents": wallet, "recipientCents": recipient,
            "endReason": final["reason"] if final["decision"] != "ALLOW" else (
                "The 25-attempt fixture ended; the disabled control did not stop it." if scenario.bypass else
                "The requested 100 transfers are complete; the approved $100 budget was spent.")}
