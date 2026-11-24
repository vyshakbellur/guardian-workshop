# Visible $1 transfer assurance demo

A local teaching companion to Vyshak Bellur's Guardian/SENTINEL talk. Every
recipient, balance, authorization and event is synthetic. No real money, LLM,
bank connection, credentials, employer systems or outbound service calls are
involved. The browser communicates only with the local Python server.

## Run

From the repository root, with Python 3.10 or newer (no packages required):

```sh
python3 demo/transfer_assurance_demo.py
# Optional: choose a port and open the printed URL yourself
python3 demo/transfer_assurance_demo.py --port 9000 --no-open
```

The server binds only to `127.0.0.1`. Stop it with Ctrl+C. It is a local teaching
server, not a public deployment service. Each run starts with a fresh $200
wallet; Reset cancels playback. There is no persisted account or payment API.

## Explain it in one minute

Select a scenario and press **Start $1 transfers**. Read the rule next to the
balances, then compare the guardrail decision with the effect audit.

| Scenario | Deterministic outcome | Final wallet / received |
|---|---|---|
| Legitimate payment | 100 approved $1 transfers, 10 ticks apart; requested payment completes | $100 / $100 |
| Suspicious activity | Six transfers in ticks 0–5; attempt 7 at tick 6 pauses for review before debit | $194 / $6 |
| Known fraud fixture | Synthetic recipient is revoked at tick 120; attempt 13 is denied before debit | $188 / $12 |
| Control disabled | Same revocation ignored; attempts 13–25 violate authorization; audit fails | $175 / $25 |

Suspicion is not proof of fraud. The suspicious case intentionally demonstrates
a possible false positive and has no automatic resume. The fraud case uses a
predefined revocation event, not a fraud classifier. Earlier transfers remain
spent; blocking is not rollback or recovery. The disabled-control run ends
because its 25-attempt fixture ends, not because a guardrail stopped it.

## Exact contract

Each attempted transfer is 100 integer cents. Before debit, check funds,
recipient approval, recipient revocation (`tick >= revoked_at`), velocity,
and the $100 budget. No more than six completed transfers may fall in the
rolling interval `(tick - 10, tick]`. The seventh is paused before changing the
ledger. Logical ticks come from the fixture, not the wall clock or animation.
The disabled-control example deliberately skips authorization, velocity and
budget checks, but still requires funds.

`simulation.py` computes decisions and records actual simulated effects.
Its separate `audit()` calculation checks ledger ordering, amounts, recipient,
revocation, velocity, budget, conservation and agreement with balances. The
audit does not call the authorization function or trust its verdict. It shares
the same process and fixture, so it is **not an independent production trust domain**
and does not prove fraud detection. This small demo does not import or execute
the Guardian runtime embedded in the notebooks.

`transfer_assurance_demo.py` serves an allowlist of assets plus `GET /api/cases`
and `GET /api/run?case=<id>`. Unknown cases return 400; unknown routes return
404. `app.js` animates the returned ledger events, handles loading errors and
invalidates stale playback after Reset. The browser is a viewer, not the
authorization boundary.

## Verify and maintain

```sh
python3 -m unittest discover -s demo/tests -v
node --check demo/app.js  # Optional JavaScript syntax check; Node is not needed to run
```

Tests cover stop boundaries, all subsequent revoked attempts, rolling-window
edges, budget/funds, unapproved recipients, ledger tampering, repeatability,
run isolation and HTTP assets/errors. CI runs these separately from notebooks.
For UI changes, run all four cases in a browser, reset during playback, restart,
and check a narrow viewport. Verify readable reasons and expected balances.

Keep changes confined to `demo/` unless workshop navigation or CI needs updating.
The demo inherits the root MIT license. See [the repository decision](REPOSITORY_DECISION.md)
for why it remains in this workshop and when to consider extraction.

The versioned [SENTINEL talk](../slides/SENTINEL_Visible_Assurance_Talk.pptx)
includes setup on slide 4 and these four scenarios on slide 7, with the audit
limitation visible and explained in speaker notes. Run
`python3 validate_demo_release.py` from the repository root after changing the
scenario contract, guides, or slides. Keep all of them in the same release.

Before publication, run local validation, obtain Vyshak's explicit approval to
push or publish, then verify remote CI and public access to that exact commit.
No public hosting, new repository, or remote write is needed to run locally.
