"""Keep tested language rules and revisit the exact same Book Study excerpt."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import NamedTemporaryFile

import trial

SCHEMA = "motif.language-study-checkpoint.v0"
MAX_CHECKPOINT = 32_768
FIRST = "default-step-inclusive"
SECOND = "positive-step-stride"
TERM = "Lua numeric for advances by the supplied positive integer step"
PROBES = """for i=1,5,2 do print(i) end
for i=2,6,3 do print(i) end
for i=4,7,10 do print(i) end
"""
PREDICTED = [1, 3, 5, 2, 5, 4]


def stride_cases():
    return json.loads((trial.HERE / "stride_cases.json").read_text(encoding="ascii"))


def stride_program(cases, use_stride):
    if type(use_stride) is not bool:
        raise ValueError("Missing stride capability decision.")
    # Use the same bounded integer-window checker as the original trial.
    trial.program(cases, True)
    if any(type(c.get("step")) is not int or not 1 <= c["step"] <= 100 for c in cases):
        raise ValueError("Stride must be a positive bounded integer.")
    step = "step" if use_stride else "1"
    lines = [f"""local function count_sampled(rows, lo, hi, minimum, step)
  local total = 0
  for i = lo, hi, {step} do
    if rows[i] >= minimum then total = total + 1 end
  end
  return total
end"""]
    for c in cases:
        values = ",".join(str(x) for x in c["rows"])
        lines.append(f'print(count_sampled({{{values}}}, {c["start"]}, {c["stop"]}, {c["minimum"]}, {c["step"]}))')
    return "\n".join(lines) + "\n"


def stride_packet(snapshot, first):
    previous = trial.native.read_packet(first)
    # One additional reviewed interpretation of the same excerpt.
    source = previous["claims"][0]["source"]
    return trial.native.build(snapshot["id"], [
        {"kind": "language", "term": TERM, "sign": "YES", "source": source},
    ])


def stride_receipt(snapshot, packet, runner):
    proof = trial.native.check_and_read(packet, snapshot, "language", TERM)
    if proof["four_value"] != "SUPPORTED":
        raise ValueError("Stride rule lacks unopposed reviewed evidence.")
    observed = trial.run(PROBES, runner)
    if observed != PREDICTED:
        raise ValueError("Lua probes contradicted the reviewed stride rule.")
    cases = stride_cases()
    result = {
        "book_verdict": proof["four_value"],
        "runtime": {"predicted": PREDICTED, "observed": observed},
        "depends_on": FIRST,
    }
    for key, use_stride in (("with_cartridge", True), ("unit_step_control", False)):
        code = stride_program(cases, use_stride)
        result[key] = trial.score(cases, trial.run(code, runner))
        result[key]["program_sha256"] = sha256(code.encode()).hexdigest()
    return result


def require_passing(receipt, case_count):
    if receipt.get("with_cartridge", {}).get("passed") != case_count:
        raise ValueError("Held-out cases did not pass; no rule saved.")


def load_state(path, source_id):
    try:
        with path.open("rb") as f:
            raw = f.read(MAX_CHECKPOINT + 1)
    except FileNotFoundError:
        return {"schema": SCHEMA, "source_book_id": source_id, "rules": []}
    if len(raw) > MAX_CHECKPOINT:
        raise ValueError("Oversized study checkpoint.")
    state = json.loads(raw)
    if (not isinstance(state, dict) or set(state) != {"schema", "source_book_id", "rules"}
            or state["schema"] != SCHEMA or state["source_book_id"] != source_id
            or not isinstance(state["rules"], list) or not 1 <= len(state["rules"]) <= 2):
        raise ValueError("Study checkpoint does not match this source or version.")
    return state


def write_state(path, state):
    # Local, single-writer experiment. Interrupted writes leave the prior file intact.
    tmp = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as f:
            tmp = Path(f.name)
            f.write(json.dumps(state, indent=2, ensure_ascii=True) + "\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def advance(path, snapshot, runner):
    first_packet = trial.reviewed_packet(snapshot)
    state = load_state(path, snapshot["id"])
    if runner is None:
        return {"status": "READ_NOT_TESTED", "saved_rules": len(state["rules"])}
    first = trial.evaluate(snapshot, first_packet, runner)
    require_passing(first, len(trial.tasks()))
    checked = [{"id": FIRST, "packet": trial.native.read_packet(first_packet), "receipt": first}]
    if state["rules"] and state["rules"][0] != checked[0]:
        raise ValueError("Saved first rule or receipt differs from fresh replay; checkpoint unchanged.")
    if state["rules"]:
        packet = stride_packet(snapshot, first_packet)
        second = stride_receipt(snapshot, packet, runner)
        require_passing(second, len(stride_cases()))
        checked.append({"id": SECOND, "packet": trial.native.read_packet(packet), "receipt": second})
    if len(state["rules"]) == 2:
        if state["rules"] != checked:
            raise ValueError("Saved second rule or receipt differs from fresh replay; checkpoint unchanged.")
        return {"status": "NO_NEW_RULE", "saved_rules": 2}
    state["rules"] = checked
    write_state(path, state)
    return {"status": "ADDED", "saved_rules": len(checked), "rule": checked[-1]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkpoint", type=Path, help="local JSON checkpoint (created or updated)")
    args = parser.parse_args()
    try:
        source = sys.stdin.buffer.read(8193)
        if len(source) > 8192:
            raise ValueError("Expected the short trial source snapshot.")
        print(json.dumps(advance(args.checkpoint, json.loads(source), trial.runtime()), indent=2))
    except (OSError, ValueError, RecursionError, subprocess.SubprocessError) as exc:
        parser.exit(2, f"HOLD: {exc}\n")


if __name__ == "__main__":
    main()
