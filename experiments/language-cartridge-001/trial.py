"""Run a bounded language-cartridge experiment; book text is never code."""
from __future__ import annotations

import argparse
from hashlib import sha256
from html import escape
from io import BytesIO
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "book-cartridge-001"))
import book_cartridge as native

SOURCE = "https://www.lua.org/pil/4.3.4.html"
EXCERPT = ("for each value of var from exp1 to exp2, using exp3 "
           "as the step to increment var")
TERM = "Lua numeric for with integer bounds and default step includes its stop if reached"
PROBES = "for a,b in ipairs({{4,4},{4,3},{4,6}}) do\n" \
         "  local n=0; for i=b[1],b[2] do n=n+1 end; print(n)\nend\n"
PREDICTED = [1, 0, 3]


def chapter_epub():
    """Deterministically wrap the short attributed excerpt for real Book Study intake."""
    buffer = BytesIO()
    with ZipFile(buffer, "w") as z:
        from zipfile import ZipInfo
        for name, body in (
            ("mimetype", "application/epub+zip"),
            ("META-INF/container.xml", '<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container" version="1.0"><rootfiles><rootfile full-path="book.opf" media-type="application/oebps-package+xml"/></rootfiles></container>'),
            ("book.opf", '<package xmlns="http://www.idpf.org/2007/opf" unique-identifier="id" version="2.0"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>Numeric for trial excerpt</dc:title><dc:language>en</dc:language><dc:identifier id="id">urn:motif:language-cartridge-001</dc:identifier></metadata><manifest><item id="s" href="excerpt.xhtml" media-type="application/xhtml+xml"/><item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/></manifest><spine toc="ncx"><itemref idref="s"/></spine></package>'),
            ("excerpt.xhtml", f'<html xmlns="http://www.w3.org/1999/xhtml"><head><title>Numeric for</title></head><body><blockquote><p>{escape(EXCERPT)}</p></blockquote></body></html>'),
            ("toc.ncx", '<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1"><head><meta name="dtb:uid" content="urn:motif:language-cartridge-001"/><meta name="dtb:depth" content="1"/><meta name="dtb:totalPageCount" content="0"/><meta name="dtb:maxPageNumber" content="0"/></head><docTitle><text>Numeric for trial excerpt</text></docTitle><navMap><navPoint id="s" playOrder="1"><navLabel><text>Numeric for</text></navLabel><content src="excerpt.xhtml"/></navPoint></navMap></ncx>'),
        ):
            z.writestr(ZipInfo(name), body)
    return buffer.getvalue()


def reviewed_packet(snapshot):
    # This is a pre-reviewed hypothesis for this one excerpt, not natural-language induction.
    book_id = sha256(chapter_epub()).hexdigest()
    if (not isinstance(snapshot, dict) or snapshot.get("id") != book_id
            or snapshot.get("kind") != "epub"
            or snapshot.get("sections") != [{"label": "Section 1", "passages": [EXCERPT]}]):
        raise ValueError("Use the matching excerpt EPUB and its Book Study extraction.")
    return native.build(book_id, [{
        "kind": "language", "term": TERM, "sign": "YES",
        "source": {"section": 0, "passage": 0, "digest": sha256(EXCERPT.encode()).hexdigest()},
    }])


def runtime():
    for binary in ("lua5.4", "lua5.3", "texlua"):
        if path := shutil.which(binary):
            return (str(Path(path).absolute()), "--luaonly" if binary == "texlua" else "-E")
    return None


def run(source, runner):
    # Call only with fixed probes or code built by program() from checked integers.
    with TemporaryDirectory() as folder:
        script = Path(folder) / "trial.lua"
        script.write_text(source, encoding="ascii")
        result = subprocess.run([*runner, str(script)], cwd=folder, env={"LC_ALL": "C"},
                                stdin=subprocess.DEVNULL, capture_output=True,
                                timeout=5, check=True, encoding="ascii")
    lines = result.stdout.splitlines()
    if any(re.fullmatch(r"[0-9]{1,4}", line) is None for line in lines):
        raise ValueError("Unexpected Lua output.")
    return [int(line) for line in lines]


def tasks():
    return json.loads((HERE / "tasks.json").read_text(encoding="ascii"))


def program(cases, inclusive):
    if type(inclusive) is not bool or not 1 <= len(cases) <= 100:
        raise ValueError("Expected a bound hypothesis and bounded cases.")
    for c in cases:
        values = c["rows"]
        lo, hi, minimum = c["start"], c["stop"], c["minimum"]
        if (not isinstance(values, list) or len(values) > 100
                or any(type(x) is not int or not -10000 <= x <= 10000 for x in [*values, lo, hi, minimum])
                or not 1 <= lo <= len(values) + 1 or not 0 <= hi <= len(values)):
            raise ValueError("Invalid bounded integer window.")
    stop = "hi" if inclusive else "hi - 1"
    lines = [f"""local function count_matching(rows, lo, hi, minimum)
  local total = 0
  for i = lo, {stop} do
    if rows[i] >= minimum then total = total + 1 end
  end
  return total
end"""]
    for c in cases:
        values = ",".join(str(x) for x in c["rows"])
        lines.append(f'print(count_matching({{{values}}}, {c["start"]}, {c["stop"]}, {c["minimum"]}))')
    return "\n".join(lines) + "\n"


def score(cases, actual):
    if len(actual) != len(cases):
        raise ValueError("Lua did not return one count per test.")
    details = [{"id": c["id"], "expected": c["expected"], "actual": got,
                "pass": c["expected"] == got} for c, got in zip(cases, actual)]
    return {"status": "RAN", "passed": sum(d["pass"] for d in details),
            "total": len(cases), "cases": details}


def evaluate(snapshot, raw, runner):
    proof = native.check_and_read(raw, snapshot, "language", TERM)
    receipt = {
        "schema": "motif.language-cartridge-trial.v0", "source": SOURCE,
        "edition": "First edition (Lua 5.0), short excerpt packaged for Book Study",
        "snapshot_id": snapshot["id"], "cartridge_checksum": native.read_packet(raw)["checksum_sha256"],
        "target_rule": TERM, "book_verdict": proof["four_value"],
        "runtime": {"status": "READ_NOT_TESTED"},
        "no_cartridge": {"status": "ABSTAINED"},
        "with_cartridge": {"status": "NOT_RUN"},
        "exclusive_stop_control": {"status": "NOT_RUN"},
    }
    if proof["four_value"] != "SUPPORTED":
        receipt["with_cartridge"] = {"status": "ABSTAINED", "reason": "No unopposed reviewed rule."}
        return receipt
    if runner is None:
        return receipt
    # An unopposed book claim still cannot enable generation until Lua confirms it.
    try:
        observed = run(PROBES, runner)
        version = subprocess.run([*runner, "--version"] if runner[1] == "--luaonly"
                                 else [*runner, "-v"], env={"LC_ALL":"C"}, stdin=subprocess.DEVNULL,
                                 capture_output=True, encoding="ascii", timeout=5)
    except (OSError, UnicodeError, ValueError, subprocess.SubprocessError) as exc:
        receipt["runtime"] = {"status": "ERROR", "reason": type(exc).__name__}
        return receipt
    receipt["runtime"] = {"status": "MATCH" if observed == PREDICTED else "MISMATCH",
                          "command": Path(runner[0]).name,
                          "version": (version.stdout or version.stderr).split("\n", 1)[0],
                          "predicted": PREDICTED, "observed": observed}
    if observed != PREDICTED:
        receipt["with_cartridge"] = {"status": "ABSTAINED", "reason": "Runtime contradicted the rule."}
        return receipt
    cases = tasks()
    for key, inclusive in (("with_cartridge", True), ("exclusive_stop_control", False)):
        generated = program(cases, inclusive)
        try:
            receipt[key] = score(cases, run(generated, runner))
        except (OSError, UnicodeError, ValueError, subprocess.SubprocessError) as exc:
            receipt[key] = {"status": "ERROR", "reason": type(exc).__name__}
        receipt[key]["program_sha256"] = sha256(generated.encode()).hexdigest()
    return receipt


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--make-source", type=Path, help="write the short attributed trial excerpt EPUB")
    ap.add_argument("--packet", type=Path, help="save the reviewed native MOTIF packet")
    ap.add_argument("--program", type=Path, help="save the emitted Lua program if runtime probes pass")
    opts = ap.parse_args()
    if opts.make_source:
        opts.make_source.write_bytes(chapter_epub())
        return
    try:
        data = sys.stdin.buffer.read(8193)
        if len(data) > 8192:
            raise ValueError("Expected the short trial source snapshot.")
        snapshot = json.loads(data)
        raw = reviewed_packet(snapshot)
        receipt = evaluate(snapshot, raw, runtime())
        if opts.packet:
            opts.packet.write_text(raw, encoding="utf-8")
        if opts.program and receipt["with_cartridge"]["status"] == "RAN":
            opts.program.write_text(program(tasks(), True), encoding="ascii")
        print(json.dumps(receipt, indent=2))
        if receipt["with_cartridge"].get("passed") != len(tasks()):
            ap.exit(1)
    except (OSError, ValueError, RecursionError) as exc:
        ap.exit(2, f"HOLD: {exc}\n")


if __name__ == "__main__":
    main()
