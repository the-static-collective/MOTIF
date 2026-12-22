# LANGUAGE-CARTRIDGE-001: one Lua rule that changes generated code

Can a book teach an existing emitter a **new, usable rule**? This pilot tests
one rule the emitter starts without, not a language the underlying AI has never
seen. It does not train or call an LLM.

1. Human Terminal extracts an EPUB containing a short, attributed excerpt from
   Roberto Ierusalimschy's [Programming in Lua, first edition, §4.3.4](https://www.lua.org/pil/4.3.4.html).
2. A reviewed hypothesis from that excerpt says that an ascending numeric
   `for` with default step includes its integer limit if reached. Native MOTIF
   rechecks the passage in the extraction and reports whether the reviewed
   label is supported, opposed, absent, or conflicted. This is not a truth check.
3. A separate Lua runtime probes single-item, empty, and three-item loops.
   Only an unopposed label and matching probes enable this trial's fixed emitter.
   It never runs code copied from the source or from a cartridge.
4. The emitter generates a new program that counts rows at or above a threshold
   in an inclusive selection. Six cases were specified before implementing the
   emitter; expected counts are only used by the scorer, not the emitter.

In the [recorded run](receipt.example.json), real Lua 5.3 (via texlua) matched
all three probes. The generated program passed **6/6** held-out cases. A forced
exclusive-stop mutation using the same scaffold passed **3/6**. The real
no-cartridge baseline abstained rather than guessing. That mutation is a
mechanical control, not a score for another system or model.

Without Lua, the rule is read but not tested. When the reader evidence conflicts
or runtime probes disagree, no accepted program is generated. In the local
run, Book Study extracted the demo EPUB and MOTIF checked the resulting
native packet. The fixture wraps just the cited excerpt, not the whole book.
The emitter already knows the scaffold and this narrow translation task.
There is no rule extraction from arbitrary books, no open-ended code generation,
and no compiler generator here. A useful next trial would load a second,
independently sourced rule through the same checked interface.

## Replay

Check out MOTIF at this branch and Workbench at
[`0adc772`](https://github.com/the-static-collective/static-workbench/tree/0adc7725bc9b85a620ec3399a712ed20852600ba)
(Workbench draft #135; install its local Python dependencies). Use Lua 5.3,
5.4, or texlua already on PATH. No downloads or network requests occur during
the trial.

From the MOTIF root (replace the Workbench path):

```sh
trial="$PWD/experiments/language-cartridge-001/trial.py"
tmp="$(mktemp -d)"
python "$trial" --make-source "$tmp/numeric-for.epub"
(
  cd /path/to/static-workbench
  python -m static_workbench.book_cartridge extract "$tmp/numeric-for.epub"
) | python "$trial" --packet "$tmp/cartridge.json" --program "$tmp/generated.lua"
```

The command prints a comparison receipt and exits nonzero if the target does
not pass. The native cartridge remains read-only; the optional Lua file is
produced separately by the fixed emitter, never loaded from an incoming packet.

## Save a rule and revisit the same book

This uses **the exact same EPUB bytes** as the first trial. The first invocation
of `revisit.py` saves the native packet and the verified receipt for the
inclusive default-step rule. The next fresh invocation reloads and replays
that result, then tests one new reviewed hypothesis from the same passage:
an explicit positive integer step advances by the supplied amount. The new
program counts matching samples at every Nth row within a selection.

The original rule and receipt remained identical (6/6); the stride-aware
program passed 6/6 new cases, versus 2/6 for the same program forced to step
by one. The third visit has no additional reviewed hypothesis and leaves the
checkpoint untouched. See [the recorded checkpoint](checkpoint.example.json).

From the Workbench checkout, with the EPUB above already created:

```sh
python -m static_workbench.book_cartridge extract "$tmp/numeric-for.epub" \
  | python "$(dirname "$trial")/revisit.py" "$tmp/study.json"
```

Run that same command again to append the stride rule. The checkpoint stores
source ID, packets and receipts, not book prose. It is a local, single-writer
pilot: use the same Lua runner to revalidate a saved checkpoint (the runtime
banner is part of the receipt). Changed source, changed measurements, or
corrupted state stop without replacing it. Without an installed runtime
nothing new is saved. Each rule began as a reviewed hypothesis; rereading
doesn't invent hypotheses or keep learning indefinitely.
