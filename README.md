# Guardian Workshop — Synthetic Transfer Demo and Standalone Labs

Participant kit for talks and workshops about deterministic assurance
boundaries for agentic systems.

Each notebook in `labs/` embeds a SHA-256-verified snapshot of the minimal
Guardian runtime and the synthetic fixture it needs. You can upload one
notebook by itself to Google Colab; you do not need to clone the Guardian source
repository or download a separate data directory.

## Presentations included in this repository

- [API World 2026 public research brief](slides/API_World_2026_Guardian_LinkedIn_Visual.pptx)
- [Visible assurance talk: right tools, calls, authorizations, and effects](slides/SENTINEL_Visible_Assurance_Talk.pptx)

Both editable PowerPoint decks are versioned in `slides/` alongside the code.
The SENTINEL talk includes the browser setup, four transfer scenarios, and audit
limitations. The API World brief covers the notebook experiments and points to
the optional demo. See [slide notes and scope](slides/README.md).

## Visible $1 transfer demo

The browser-based demo shows an approved payment, a suspicious burst paused
for review, a revoked synthetic recipient blocked before the next debit, and
a disabled-control comparison. Each stop has a computed, visible rule; a
separate ledger audit verifies the simulated effects.

```bash
python3 demo/transfer_assurance_demo.py
```

Run from the repository root. No installation is required beyond Python 3.10
or newer; Jupyter and the notebook dependencies are not needed. The server
opens `http://127.0.0.1:8765` and binds only to your own computer.

| Scenario | Outcome | Wallet / received |
|---|---|---|
| Legitimate payment | 100 approved transfers complete | $100 / $100 |
| Suspicious activity | Attempt 7 pauses at the velocity limit | $194 / $6 |
| Known fraud fixture | Attempt 13 is denied at recipient revocation | $188 / $12 |
| Control disabled | 25-attempt fixture ends; audit detects 13 unauthorized effects | $175 / $25 |

All data is synthetic. The audit uses a separate calculation in the same process
and fixture, **not an independent production observer**. The demo enforces a
predefined revocation; it is not a fraud classifier. Earlier transfers remain
spent. It does not execute the Guardian runtime embedded in the labs. See the
[demo guide](demo/README.md) for the scenarios, safety boundaries, and caveats.

## Run in Google Colab

Open any lab directly in Colab:

- [Lab 1 — Intent Collision](https://colab.research.google.com/github/vyshakbellur/guardian-workshop/blob/main/labs/01_intent_collision.ipynb)
- [Lab 2 — Latency–Security Curve](https://colab.research.google.com/github/vyshakbellur/guardian-workshop/blob/main/labs/02_latency_curve.ipynb)
- [Lab 3 — Stateful Chain](https://colab.research.google.com/github/vyshakbellur/guardian-workshop/blob/main/labs/03_stateful_chain.ipynb)
- [Lab 4 — False-Positive Math](https://colab.research.google.com/github/vyshakbellur/guardian-workshop/blob/main/labs/04_false_positive_math.ipynb)
- [Lab 5 — Cache Staleness](https://colab.research.google.com/github/vyshakbellur/guardian-workshop/blob/main/labs/05_cache_staleness.ipynb)

Then choose **Runtime → Run all**. You can also download a notebook from
`labs/` and upload it through **File → Upload notebook** in Colab.

GitHub and Bitbucket can store and render notebooks, but they do not execute
them. Colab itself requires internet access; the experiments do not call an
LLM, API, Redis, or external security service.

## Run notebooks locally (optional)

Python 3.10 or newer is required.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
jupyter notebook labs/01_intent_collision.ipynb
```

## Labs

1. **Intent Collision** — compare coarse RBAC with trusted consequence
   attributes and the deterministic risk floor.
2. **Latency–Security Curve** — sweep four controlled risk mixes across 5,000
   fixed-seed proposals and compare full versus progressive validation.
3. **Stateful Chain** — show how four individually permitted steps compose into
   a denied transmission when lineage is tracked.
4. **False-Positive Math** — scale a per-decision false-block rate to operational
   request volumes.
5. **Cache Staleness** — compare no cache, static TTL, risk-adaptive TTL, and
   policy-version invalidation after revocation.

## What is and is not included

- Included: the deterministic Guardian code exercised by these labs, synthetic
  `.invalid` attack destinations, generated workloads, fixed-seed simulations,
  and a standalone educational transfer demo.
- Not included: the approximately 2 GB RCAEval corpus used for the separate
  375-context audit, production logs, malware, model inference, or Redis.
- The 375-context result is an instructor benchmark result, not a hidden input
  to these notebooks. These notebooks are intentionally small take-home labs.

## Verify the release

Check demo behavior and consistency between code, documentation and slides:

```bash
python3 -m unittest discover -s demo/tests -v
python3 validate_demo_release.py
node --check demo/app.js  # Optional syntax check; Node is not needed to run the demo
```

Check notebook file integrity without starting Jupyter:

```bash
python validate_release.py --checksums-only
```

Execute every notebook from a fresh temporary directory:

```bash
python validate_release.py
```

The second command requires Jupyter and the packages in `requirements.txt`.
The notebooks are generated artifacts; changes should be made in the Guardian
source repository and rebuilt, not edited directly here.

## Release and sharing

Keep the demo files, both PPTX decks, and guides in the same release commit.
The workflows in `.github/workflows/` validate the demo and notebooks separately.
After local validation and maintainer approval to publish, push the approved
commit, confirm remote CI succeeds and the commit is publicly accessible, then
use a commit-specific code link for announcements. Local checks alone do not
establish remote CI success or public availability.

## Safety

All destinations are reserved `.invalid` domains and all secrets are synthetic
canaries. The labs propose and authorize actions but do not execute external
tools or network requests.
