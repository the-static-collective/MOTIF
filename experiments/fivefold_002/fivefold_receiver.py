"""FIVEFOLD-002: independent MOTIF graph-interpreter and portable-method receiver.

All worlds, roles and permissions are synthetic. No real-world transfer or
human-capability measurement is claimed. Admission applies to planning ONLY.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

_EXPERIMENTS = Path(__file__).resolve().parents[1]
for _relative in ("002", "006", "007"):
    _folder = str(_EXPERIMENTS / _relative)
    if _folder not in sys.path:
        sys.path.insert(0, _folder)

from motif002 import F, Verb
from composition import Call, Trace, checked_apply, compile_trace, replay
from inheritance import HOLD, Receiver, export_method, verify_packet

CAPACITIES = ("LIVE", "MAKE", "REPAIR", "REMEMBER", "BEGIN_AGAIN")
STATES = ("need", "sustained", "made", "repaired", "remembered", "restartable")
SOURCE_ID = "MOTIF_MAIN_020f96b9501cd015fe940af4ff9b0c4ff0c9873b"
PROTOCOL = "fivefold.independent-motif-replay/v0"
_SEED = re.compile(r"^[a-z][a-z0-9_-]{0,47}$")


def _seed(seed: str) -> str:
    if not isinstance(seed, str) or not _SEED.fullmatch(seed):
        raise ValueError("Seed must be a nonempty bounded synthetic token.")
    return seed


def world(seed: str, permission: bool = True):
    """MOTIF's typed graph, not Dogram's scalar state machine."""
    seed = _seed(seed)
    facts = {F("bike", seed), F("need", seed)}
    if permission:
        facts.add(F("permits", seed, "fivefold"))
    return frozenset(facts)


def operations():
    """A source-owned toy graph grammar with an explicit permission guard."""
    return {
        capacity: Verb(
            "verb-fivefold-" + capacity.lower().replace("_", "-"),
            ("bike",),
            frozenset({F(STATES[index], "?0"), F("permits", "?0", "fivefold")}),
            frozenset({F(STATES[index + 1], "?0")}),
            frozenset({F(STATES[index], "?0")}),
            1,
        )
        for index, capacity in enumerate(CAPACITIES)
    }


def donor_packet():
    """Export a pinned abstract macro, not a donor scene or action authority."""
    source = operations()
    catalog = {verb.id: verb for verb in source.values()}
    donor = world("donor-sample")
    calls = tuple(Call(source[step].id, ("donor-sample",)) for step in CAPACITIES)
    observed = replay(donor, calls, catalog)
    macro = compile_trace(Trace(donor, calls, observed), catalog)
    catalog[macro.id] = macro
    packet = export_method(macro.id, catalog, origin_claim="FIVEFOLD_UNVERIFIED_A")
    verify_packet(packet)
    return packet


def walk_locally(seed: str, catalog):
    """Independent per-step execution through MOTIF-006 checked graph rewrites."""
    state = world(seed)
    trace = ["need"]
    source = operations()
    for index, name in enumerate(CAPACITIES):
        state = checked_apply(state, source[name].id, (seed,), catalog)
        found = [label for label in STATES if F(label, seed) in state]
        if found != [STATES[index + 1]]:
            raise AssertionError("Intermediate graph state is ambiguous.")
        trace.append(found[0])
    return state, trace


def artifact_digest(seed: str, trace: list[str]) -> str:
    """A separately implemented copy of the *wire* serialization contract.

    Matching this hash to Dogram detects some cross-implementation drift. It
    does not establish distinct mathematical origin or operator novelty.
    """
    raw = json.dumps(
        {"seed": seed, "trace": trace},
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def simulate(seed: str, *, admit_plan_only: bool = False, permission: bool = True):
    """Require a caller's explicit synthetic planning admission before replay."""
    seed = _seed(seed)
    packet = donor_packet()
    receiver = Receiver("FIVEFOLD_LOCAL_B")
    ticket = receiver.offer(packet)
    local_world = world(seed, permission=permission)
    try:
        preview = receiver.preview(ticket, local_world, (seed,))
    except HOLD:
        return {
            "schema": PROTOCOL,
            "disposition": "HOLD_PRECONDITION",
            "reason": "LOCAL_SIMULATION_NOT_AVAILABLE",
            "public_operator_admission": False,
            "real_world_transfer_verified": False,
        }
    if not admit_plan_only:
        return {
            "schema": PROTOCOL,
            "disposition": "HOLD_LOCAL_REVIEW",
            "preview_digest": preview.preview_digest,
            "source_claim": SOURCE_ID,
            "method_checksum": ticket,
            "public_operator_admission": False,
            "real_world_transfer_verified": False,
        }
    receiver.review(
        ticket, "ADMIT_PLAN_ONLY", "EXPLICIT_SYNTHETIC_FIXTURE_REVIEWER",
        preview.preview_digest,
    )
    final = receiver.simulate_admitted(ticket, local_world, (seed,))
    stepped, trace = walk_locally(seed, receiver.local_catalog)
    if stepped != final or F("restartable", seed) not in final:
        raise AssertionError("Portable macro diverges from independent primitive replay.")
    return {
        "schema": PROTOCOL,
        "disposition": "SIMULATED_PLAN_ONLY",
        "seed": seed,
        "trace": trace,
        "artifact_digest": artifact_digest(seed, trace),
        "source_claim": SOURCE_ID,
        "method_checksum": ticket,
        "preview_digest": preview.preview_digest,
        "local_review": "EXPLICIT_SYNTHETIC_FIXTURE_REVIEWER",
        "public_operator_admission": False,
        "real_world_transfer_verified": False,
    }


__all__ = [
    "CAPACITIES", "STATES", "world", "operations", "donor_packet",
    "walk_locally", "artifact_digest", "simulate",
]
