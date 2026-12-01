# Optional structured review record

Use a JSON sidecar when records are long, a revision needs reliable ID matching, or the user requests an inspectable handoff. A concise in-chat/Markdown register remains sufficient for ordinary work. The example is wholly synthetic: [review-record.example.json](../templates/review-record.example.json).

Run the local checker only on an authorized task file:

```bash
python scripts/check_review_record.py path/to/review-record.json
```

This original standard-library CLI reads only the named JSON file, at most 2 MiB, and makes no network/model calls or filesystem searches. It writes JSON to stdout with fixed rule codes, structural locations and valid opaque IDs, not manuscript excerpts. This does not make the surrounding hosted assistant a local-only environment.

## Record contract

- `schema_version`: `spre-review-record/1`; `scope`: full/focused/preliminary/revision.
- `recommendation`: Accept/Minor Revision/Major Revision/Reject/Withheld. Withheld is an assessment state, not a journal decision. Include `withheld_reason` when used.
- `findings`: IDs, Major/Minor severity, A/B/C/D evidence status, state, anchor, observation, evidence, rationale, consequence and action. Major findings include `adjudication` with outcome retained/narrowed/withdrawn/unresolved and a reason. States: open/resolved/withdrawn/merged/not_assessable; a merged item names a surviving `merged_into` ID.
- `recommendation_basis`: IDs of surviving findings used for a substantive adverse recommendation. Empty is valid for an excellent paper with no necessary corrections; resolved or withdrawn findings cannot be used to keep a negative decision in place.
- Optional `claims`: ID, anchor, support supported/partial/unsupported/not_assessable, evidence_anchors and finding_ids. A supported/partial label needs at least one declared evidence anchor; the program cannot verify its truth.
- Optional `roadmap`: finding_id, required boolean, completion_evidence and depends_on finding IDs. Dependencies must be known, non-self-referential and acyclic. Keep optional extensions out of required acceptance conditions.
- Optional `revisions`: finding_id, disposition, basis and revised_anchor for resolved/partial findings. Dispositions are resolved/partial/unresolved/not_assessable/withdrawn. A letter's promise alone is not revised evidence.

Collections have a limit of 2,000 items each. Opaque IDs use one to four capital letters, an optional hyphen and one to six digits, e.g. F01 or F-001. Keep names and quotations in the private content fields, not IDs. Duplicate JSON keys and nonfinite numeric literals are rejected.

## Interpretation and exits

- Exit 0, RECORD_CONSISTENT: the declared record meets these structural checks.
- Exit 1, NEEDS_RECONCILIATION: invalid/missing fields, broken links, unresolved major/positive-decision conflict, stale revision state or roadmap contradiction needs human/assistant review.
- Exit 2, INVALID_INPUT: the file could not be read as bounded strict UTF-8 JSON.

The checker neither changes the record nor chooses another recommendation. It cannot certify scientific merit, source support, location accuracy, confidentiality permission or completeness. It does not evaluate rating numbers or average them. A semantic self-audit against the actual materials is still required. Resolve a flagged contradiction through the evidence; never alter a scientific judgment just to obtain exit 0.
