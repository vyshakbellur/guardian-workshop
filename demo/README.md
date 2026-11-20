# Visible Transfer Assurance Demo

This browser demo illustrates a simple control-boundary question: when an AI
agent proposes a sequence of $1 transfers, can the system distinguish an
authorized payment from a suspicious sequence, stop further effects, and
independently verify what actually happened?

The demo is a deterministic educational simulation. It does not call an LLM,
connect to a bank, transmit data, or move money.

## Run it

Python 3.10 or newer is sufficient. No packages are required.

```bash
python3 demo/transfer_assurance_demo.py
```

Then open <http://127.0.0.1:8765> if the browser does not open automatically.

To select a different port or avoid opening a browser:

```bash
python3 demo/transfer_assurance_demo.py --port 9000 --no-open
```

## Scenarios

1. **Legitimate payment** completes 100 approved $1 transfers to Acme Supplies.
2. **Fraud detected** observes risk signals and revokes authorization after the
   twelfth transfer, blocking all subsequent effects.
3. **Fraud missed** shows why an overbroad allow decision is unsafe: suspicious
   transfers continue and the independent effect check reports the failure.

## What the demo is showing

The key idea is not that every action must be predicted deterministically.
An agent can still research, reason, or propose an action probabilistically.
The action boundary should deterministically validate the tool, arguments,
authorization, resource, and current state before execution. After execution,
an independent observer should verify that the real-world effect matched the
authorized effect.

The transfer timing and risk threshold are deliberately chosen for a visible
live demonstration. They are not fraud-detection benchmarks or production
policy recommendations.
