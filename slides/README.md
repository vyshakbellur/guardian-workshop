# Versioned presentations

Both editable PPTX files belong to this repository and ship with the demo.

- [SENTINEL visible assurance talk](SENTINEL_Visible_Assurance_Talk.pptx): slide 3 covers notebook setup; slide 4 launches the dependency-free browser demo; slide 7 gives its four outcomes and limitations.
- [API World public research brief](API_World_2026_Guardian_LinkedIn_Visual.pptx): notebook experiments, prototype boundaries and future work; slide 13 also points to the separate browser demo.

The demo starts with a synthetic $200 wallet and $0 received. It pauses attempt
7 for velocity review or denies attempt 13 after predefined recipient revocation.
Previously completed transfers remain spent. Its ledger audit shares the process
and fixture; it is not an independent production observer. Architecture slides
describe a broader intended boundary, not capabilities proven by this demo.

The API World brief's 375-context benchmark is presenter-reported. Its supporting
benchmark artifacts are not included here, and neither the transfer demo nor the
five notebooks reproduces that result. Notes identify the included notebook
sources with repository-relative paths and explicitly disclose this limitation.

When updating scenario rules, update the slide and speaker notes together with
`demo/README.md`. Run `python3 validate_demo_release.py` from the root to catch
stale scenario amounts, missing caveats, setup placeholders and local-only paths.
Visually inspect affected slides before committing. This check does not certify
PowerPoint rendering or independently validate historical benchmark claims.
