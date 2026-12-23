# FIVEFOLD-002 — MOTIF receiver

Dogram PR #182, source commit c27869478876116f3ff4c2be37507245f9763775,
provides the scalar reference grammar. This experiment uses the existing
MOTIF-002 typed graph, MOTIF-006 checked composite replay, and MOTIF-007
portable method closure/receiver, pinned initially at
020f96b9501cd015fe940af4ff9b0c4ff0c9873b.

Run from the repository root:

    python -m unittest discover -s experiments/fivefold_002 -p 'test_*.py' -v

The graph interpreter removes and adds typed state facts rather than advancing
a scalar state index. The donor exports only an abstract dependency closure.
A separate recipient must preview the exact packet and explicitly admit it
for synthetic planning. No local permission is minted by the packet.

The five primitives are authored, not induced. The macro is compiled from a
synthetic replay; its outcome is not independently observed. Both interpreters
share the declared fivefold semantics, and their wire hashes are comparable.
This is implementation diversity, not independent discovery or proof of
irreducible novelty. The source claim is not a signature.

No real-world transfer, human worth scoring, public admission, or external
execution is authorized. Tests pending actual execution.
