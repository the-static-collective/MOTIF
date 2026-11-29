# BRANCH GARDEN 001 — MOTIF

A recovery doorway, not a replacement runtime. Built directly on the original RING-003 commit 9e4fc10c02e09f8e4507ab33994bc2a3115cc3b8, retaining its RING-002 and Door Foundry ancestry. No donor branch is merged or rewritten.

## Use now

Open index.html locally (self-contained, no background network), or run from this branch's checkout:

    python navigation/branch-garden/navigate.py refs geometry
    python navigation/branch-garden/navigate.py routes semantic
    python navigation/branch-garden/navigate.py route artifact-portal
    python navigation/branch-garden/navigate.py relations

The browser and CLI use the observed 338 branch names (including this new branch) and 19 exact commit/blob-pinned source routes. Names alone do not identify a fixed revision. Six proposed cross-family routes preserve each contributor's source ownership and do not claim integrated execution.

## Native refresh and deeper source reading

The following is an explicit network request using the original RING discovery function (optionally GITHUB_TOKEN from the operator environment; never stored). Use a new output filename; existing observations are not overwritten.

    python navigation/branch-garden/navigate.py refresh --out /tmp/motif-catalog.json

After the relevant Git commit is available locally, the original source_reader and candidate_lens can inspect it without checking it out or executing its contents:

    python navigation/branch-garden/navigate.py inspect --catalog /tmp/motif-catalog.json --ref experiment/geometry-002-self-discovered-rules --query discover --prefix experiments/geometry-002
    python navigation/branch-garden/navigate.py lens --catalog /tmp/motif-catalog.json --ref experiment/geometry-002-self-discovered-rules --prefix experiments/geometry-002 --terms graph measurement question

If Git objects are missing, inspect refuses; fetch explicitly through your normal Git workflow before retrying. RING source_reader is bounded and currently searches experiments/ and docs/ with its original extension allowlist (does not cover all JS/TS or integrations). The directly inspected pinned routes cover some such files without pretending the native lens already indexes them. The original RING hypergraph and typed Door Foundry remain available; no newly observed source is silently installed or admitted to execution.

## What was found

- RING-001 originally recorded 149 non-main branch pointers (Nov 6); RING-002 already supports live paginated exact-SHA discovery, deltas and native source inspection; RING-003 adds many-to-many hypotheses.
- THOUGHT-029 is a separate typed artifact, AST and graph portal. Use as a donor for rich browsing rather than expanding RING's literal text reader into another search engine.
- ADAPTER-INVENTION and SEMANTIC-ADAPTER are useful for typed and behavioral compatibility, especially where two branches do not speak the same interface.
- FIELD sketch-to-board and 3D scene routes are substantial separate practical design capabilities.
- REASON, LEGIT, COGNITION and language-induction routes support research and learning, with explicit synthetic/finite boundaries.
- More branches remain uninspected: quantum-code, reality-iron, law-forge, genius, research, meta, fire, collective, void and the rest. The 338 names are navigable, not 338 verified method implementations.

## Provenance and limitations

Five paginated connector responses (100+100+100+38+0) yielded 338 distinct names. The connector returned no SHA for this list; ref-observation.json explicitly uses null commit fields. Each of 19 curated routes was separately read at its observed full commit and exact blob SHA. Existing test filenames were recovered from PR changed-file lists, not independently executed; the operator asked not to retest. New browser and wrapper are authored and committed, but not executed in a local checkout in this pass. No claim of deployment, full branch history or composition compatibility. No private data or arbitrary external actions.

Next: recover the exact local Alexandria census for broader history coverage, reuse THOUGHT-029 for artifact browsing, and adapt the RING-002 source reader for additional reviewed text formats and paths with explicit bounds. Then route a real question across pinned original source owners. Preserve independent branches and separate read-only navigation from native execution.
