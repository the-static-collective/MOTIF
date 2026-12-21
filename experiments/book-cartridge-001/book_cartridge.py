"""Read-only book evidence cartridges, evaluated by REASON-011's exact verdict."""
from __future__ import annotations

import argparse
import json
from hashlib import sha256
from pathlib import Path
import re
import sys
import unicodedata

SCHEMA = "motif.book-cartridge.v0"
ENGINE_PIN = "217fc66d7724660ba89b3b1e9f8197eaf57de6c745cefc50c38ce78d868bed81"
KINDS = ("language", "relationship", "skill", "other")
LIMIT = 30_000


class HOLD(ValueError):
    pass


def _digest(data):
    return sha256(json.dumps(data, sort_keys=True, ensure_ascii=True,
                             separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def _hex(value):
    return isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value) is not None


def _claim_key(kind, term):
    if (kind not in KINDS or not isinstance(term, str) or not 1 <= len(term) <= 160
            or not term.strip() or any(unicodedata.category(c)[0] == "C" for c in term)):
        raise HOLD("Invalid claim category or name.")
    return _digest([kind, " ".join(unicodedata.normalize("NFC", term).casefold().split())])


def _validate_claims(claims):
    if not isinstance(claims, list) or not 1 <= len(claims) <= 24:
        raise HOLD("Choose one to 24 reviewed book claims.")
    seen = set()
    for claim in claims:
        if not isinstance(claim, dict) or set(claim) != {"term", "kind", "sign", "source"}:
            raise HOLD("Unexpected claim fields.")
        section_key = _claim_key(claim["kind"], claim["term"])
        ref = claim["source"]
        if (claim["sign"] not in ("YES", "NO") or not isinstance(ref, dict)
                or set(ref) != {"section", "passage", "digest"} or not _hex(ref["digest"])
                or type(ref["section"]) is not int or not 0 <= ref["section"] < 300
                or type(ref["passage"]) is not int or not 0 <= ref["passage"] < 12000):
            raise HOLD("Invalid evidence locator.")
        entry = (section_key, claim["sign"], ref["section"], ref["passage"])
        if entry in seen:
            raise HOLD("Duplicate book claim.")
        seen.add(entry)
    return claims


def build(book_id, claims):
    if not _hex(book_id):
        raise HOLD("Invalid book identity.")
    _validate_claims(claims)
    claims = sorted(claims, key=lambda c: (_claim_key(c["kind"], c["term"]), c["sign"],
                                          c["source"]["section"], c["source"]["passage"]))
    body = {"schema": SCHEMA, "book_id": book_id, "claims": claims,
            "stage": "REVIEWED_BY_READER_NOT_AUTHENTICATED",
            "real_world_authority": False, "execution_permitted": False}
    encoded = json.dumps({**body, "checksum_sha256": _digest(body)}, ensure_ascii=True, indent=2) + "\n"
    if len(encoded.encode()) > LIMIT:
        raise HOLD("Oversized cartridge.")
    return encoded


def read_packet(raw):
    if not isinstance(raw, str) or len(raw.encode()) > LIMIT:
        raise HOLD("Oversized cartridge.")
    try:
        obj = json.loads(raw)
        if (not isinstance(obj, dict) or set(obj) != {"schema", "book_id", "claims", "stage",
            "real_world_authority", "execution_permitted", "checksum_sha256"}
            or obj["schema"] != SCHEMA or obj["stage"] != "REVIEWED_BY_READER_NOT_AUTHENTICATED"
            or obj["real_world_authority"] is not False or obj["execution_permitted"] is not False
            or obj["checksum_sha256"] != _digest({k: v for k, v in obj.items() if k != "checksum_sha256"})):
            raise HOLD("Changed or unsupported cartridge.")
        if not _hex(obj["book_id"]):
            raise HOLD("Invalid book identity.")
        _validate_claims(obj["claims"])
        return obj
    except (TypeError, RecursionError, ValueError) as exc:
        if isinstance(exc, HOLD):
            raise
        raise HOLD("Malformed cartridge.") from None


def verify_refs(packet, snapshot):
    if not isinstance(snapshot, dict) or snapshot.get("id") != packet["book_id"]:
        raise HOLD("Reopen the same edition to verify this cartridge.")
    sections = snapshot.get("sections")
    kind = snapshot.get("kind")
    if kind not in ("pdf", "epub") or not isinstance(sections, list) or not 1 <= len(sections) <= 300:
        raise HOLD("Invalid local evidence snapshot.")
    proof = []
    for claim in packet["claims"]:
        r = claim["source"]
        try:
            locator = sections[r["section"]]
            excerpt = locator["passages"][r["passage"]]
        except (IndexError, KeyError, TypeError):
            raise HOLD("Source passage is missing.") from None
        if (not isinstance(excerpt, str) or not 1 <= len(excerpt) <= 900
            or sha256(excerpt.encode()).hexdigest() != r["digest"]):
            raise HOLD("Source passage does not match the cartridge.")
        label = ("Page " if kind == "pdf" else "Section ") + str(r["section"] + 1)
        if locator.get("label") != label:
            raise HOLD("Source locator was changed.")
        proof.append({"label":label, "passage":r["passage"] + 1, "text":excerpt})
    return proof


def _engine():
    path = Path(__file__).resolve().parents[1] / "reason-cartridge-011" / "engine.py"
    try:
        raw = path.read_bytes()
    except OSError:
        raise HOLD("Pinned MOTIF REASON-011 source is missing.") from None
    if sha256(raw).hexdigest() != ENGINE_PIN:
        raise HOLD("Pinned MOTIF REASON-011 source has changed.")
    scope = {"__file__": str(path), "__name__": "book_cartridge_pinned_reason011"}
    exec(compile(raw, str(path), "exec"), scope)
    return scope["verdict"]


def check_and_read(raw, snapshot, kind, term):
    packet = read_packet(raw)
    checked = verify_refs(packet,snapshot)
    ask = _claim_key(kind, term)
    def literal(predicate, sign):
        return {"forum":"BOOK", "epoch":"EXACT_EDITION", "subject":packet["book_id"].upper(),
                "predicate":predicate.upper(), "sign":sign}
    facts, refs = {}, {"YES":[], "NO":[]}
    for index, c in enumerate(packet["claims"]):
        k = _claim_key(c["kind"],c["term"])
        sign = c["sign"]
        fields = literal(k,sign)
        key = tuple(fields[f] for f in ("forum","epoch","subject","predicate","sign"))
        facts.setdefault(key, {"claims":[],"rules":[]})["claims"].append("E" + str(index+1))
        if k == ask:
            refs[sign].append(checked[index])
    result = _engine()(facts,literal(ask,"YES"))
    return {"four_value":result["four_value"], "yes":refs["YES"], "no":refs["NO"],
            "authority":"READER_LABELS_WITH_MATCHING_EXTRACTED_PASSAGES_ONLY",
            "real_world_authority":False, "execution_permitted":False,
            "engine_sha256":ENGINE_PIN}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("cartridge", type=Path)
    ap.add_argument("--kind", choices=KINDS, required=True)
    ap.add_argument("--term", required=True)
    args = ap.parse_args()
    try:
        with args.cartridge.open("rb") as file:
            raw = file.read(LIMIT+1).decode()
        source = sys.stdin.buffer.read(4_500_001)
        if len(source) > 4_500_000:
            raise HOLD("Oversized source snapshot.")
        report = check_and_read(raw, json.loads(source), args.kind, args.term)
    except (ValueError, OSError, RecursionError) as exc:
        ap.exit(2, f"HOLD: {exc}\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
