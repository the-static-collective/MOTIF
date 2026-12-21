# BOOK-CARTRIDGE-001

A reader labels a proposition as supported or opposed by one exact passage. A cartridge carries that reader-authored label, its category and sign, the edition fingerprint, and the passage locator and fingerprint. It does not carry the book text or a runnable skill. No model response or passage becomes a claim without the reader acting on it.

The receiver rechecks all references against a locally re-extracted snapshot from the same file. It evaluates the requested label with the byte-pinned, original REASON-011 `verdict` function. A positive and negative annotation stay **BOTH**, an unannotated topic stays **UNDETERMINED**. The verdict is about the reader's labeled evidence, not whether the book or reader is right. Page numbering is PDF page order or EPUB spine order.

From the Human Terminal checkout, pipe the snapshot directly into MOTIF without saving book text as a separate file:

```sh
python -m static_workbench.book_cartridge extract "/path/book.pdf" |
  python /path/MOTIF/experiments/book-cartridge-001/book_cartridge.py     "/path/my-book-cartridge.json" --kind relationship --term "The gate was locked"
```

Use `--kind language`, `relationship`, `skill`, or `other` and the same claim wording. Case and whitespace are normalized. To retain conflicting accounts, use the same claim wording and opposite signs for different passages. Exported claim labels are private reading notes; share only deliberately. Evidence fingerprints detect changes, not identity, consent, or truth. There's no automatic routing, admission, or execution.

Run tests using `python -m unittest discover -s experiments/book-cartridge-001 -v`.
