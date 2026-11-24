# ADR: Keep the transfer demo inside guardian-workshop

**Status:** Proposed for Vyshak's approval; local implementation retains the existing location
**Date:** 2026-11-22
**Decider:** Vyshak Bellur

## Context and decision

Keep this demo in `demo/` as a self-contained teaching companion. It has no
runtime dependency on the notebooks or an employer system. The current audience
is talk attendees who already receive the workshop repository.

## Options considered

| Dimension | Keep in guardian-workshop | Extract a separate repository |
|---|---|---|
| Cohesion | Same assurance concepts, slides and teaching journey | Separates a visual example from its explanation |
| Audience | One link and one checkout for attendees | Shorter landing page for a standalone demo audience |
| Maintenance | Shared license, owner and CI; separate demo test job | Duplicates release, issue and documentation work |
| Reuse | Standard-library engine and local assets are isolated in one folder | Independent versioning and releases are easier |
| Complexity / cost | Low; no new infrastructure | Moderate; another repository and release lifecycle |

## Consequences

Keep the demo discoverable from the root README. Maintain its own guide and tests
so notebook dependencies are unnecessary. Do not describe it as the notebook
runtime or as a production fraud detector. The repo includes larger workshop
assets, so cloning it is heavier than downloading only the demo.

Revisit extraction if it gains a separate maintainer, deployment lifecycle,
external consumers needing versioned APIs, or an audience independent of the
talk. No such dependency is required by the current implementation. If extracted,
carry the MIT license and attribution and preserve a workshop link.

## Action items

- [x] Isolate simulation, browser presentation and local HTTP adapter.
- [x] Add deterministic behavior tests and a separate CI job.
- [x] Document scenarios and limitations.
- [ ] Vyshak reviews the recommendation and approves any remote publication.
