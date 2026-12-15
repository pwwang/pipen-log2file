# Implicit invariants — `pipen-log2file`

Scope: `pipen-log2file` logging handler and job status tracking.

Status legend: **proven** = step-by-step argument from cited lines (plus tests where noted); **argued-only** = argued from cited lines and/or a bounded hypothesis search, not a proof; **counterexample found** = minimized failing case saved as an `xfail` test in `tests/test_invariants.py`; **unverified** = not established.

| ID | Invariant | Location | Status | Opt-relevant | Evidence |
|----|-----------|----------|--------|--------------|----------|
| INV-1 | `_remove_rich_tags` is idempotent (applying it twice equals applying it once for arbitrary text) | `pipen_log2file.py:30-33, 61-75` | counterexample found | No | Argument: implementation joins the text parts of `rich.markup._parse(text)` (32). For normal markup it strips tags, but malformed bracket text changes again on a second pass: `'[/[/]]'` -> `'[/]'` -> `''` (each pass interprets a new `[/]` closer). Minimized `xfail` test `test_remove_rich_tags_idempotent_on_bracket_text`. Passing tests `test_remove_rich_tags` and `test_remove_rich_tags_identity_for_plain_text` (100 examples) cover well-formed and plain text. |
| INV-2 | `_RemoveRichMarkupFilter.filter` clears `record.args` after formatting so a record is not re-interpolated, and mutates the record once | `pipen_log2file.py:61-75` | argued-only | No | Argument: when args exist, it formats via `record.getMessage()`, stores the plain string in `msg` and empties `args` (67-71); A second filter call sees no args and calls `_remove_rich_tags` again; for well-formed text this is a no-op, but malformed bracket text can still change (INV-1). Mutating shared `LogRecord`s is an implicit contract (other handlers must accept post-mutation); argued-only. |
| INV-3 | Each job index appears in at most one job-status bucket after a non-init transition | `pipen_log2file.py:169-178` | proven | No | Argument: for any status other than 'init', the code removes the index from every bucket before appending to the new one (174-178). Note `init` appends without cleanup (171-172) — repeated init for the same index would duplicate; assumed init is once per job. Passing test `test_job_status_transitions_exclusive`. |
| INV-4 | The log handler is attached to all `pipen.*` loggers once and removed cleanly | `pipen_log2file.py:35-58` | argued-only | No | Argument: `_add_handler` checks membership before adding (44-45); `_remove_handler` checks membership before removing (57-58). Iterating `logging.root.manager.loggerDict` while plugins may create loggers concurrently is a thread-safety caveat (argued-only). |
| INV-5 | Cloud sync only applies when the pipeline workdir is a CloudPath, and uploads only when local content changed | `pipen_log2file.py:119-147` | proven | No | Argument: early return unless `pipen.workdir` is a CloudPath (123-125); compares old spec content with new mount-path content (136-143) and writes only on difference (145-146). Argued from code. |

## Details
### INV-1
- Invariant: `_remove_rich_tags` is idempotent (applying it twice equals applying it once for arbitrary text)
- Location: `pipen_log2file.py:30-33, 61-75`
- Status: **counterexample found**
- Optimization relevance: No
- Evidence: Argument: implementation joins the text parts of `rich.markup._parse(text)` (32). For normal markup it strips tags, but malformed bracket text changes again on a second pass: `'[/[/]]'` -> `'[/]'` -> `''` (each pass interprets a new `[/]` closer). Minimized `xfail` test `test_remove_rich_tags_idempotent_on_bracket_text`. Passing tests `test_remove_rich_tags` and `test_remove_rich_tags_identity_for_plain_text` (100 examples) cover well-formed and plain text.

### INV-2
- Invariant: `_RemoveRichMarkupFilter.filter` clears `record.args` after formatting so a record is not re-interpolated, and mutates the record once
- Location: `pipen_log2file.py:61-75`
- Status: **argued-only**
- Optimization relevance: No
- Evidence: Argument: when args exist, it formats via `record.getMessage()`, stores the plain string in `msg` and empties `args` (67-71); A second filter call sees no args and calls `_remove_rich_tags` again; for well-formed text this is a no-op, but malformed bracket text can still change (INV-1). Mutating shared `LogRecord`s is an implicit contract (other handlers must accept post-mutation); argued-only.

### INV-3
- Invariant: Each job index appears in at most one job-status bucket after a non-init transition
- Location: `pipen_log2file.py:169-178`
- Status: **proven**
- Optimization relevance: No
- Evidence: Argument: for any status other than 'init', the code removes the index from every bucket before appending to the new one (174-178). Note `init` appends without cleanup (171-172) — repeated init for the same index would duplicate; assumed init is once per job. Passing test `test_job_status_transitions_exclusive`.

### INV-4
- Invariant: The log handler is attached to all `pipen.*` loggers once and removed cleanly
- Location: `pipen_log2file.py:35-58`
- Status: **argued-only**
- Optimization relevance: No
- Evidence: Argument: `_add_handler` checks membership before adding (44-45); `_remove_handler` checks membership before removing (57-58). Iterating `logging.root.manager.loggerDict` while plugins may create loggers concurrently is a thread-safety caveat (argued-only).

### INV-5
- Invariant: Cloud sync only applies when the pipeline workdir is a CloudPath, and uploads only when local content changed
- Location: `pipen_log2file.py:119-147`
- Status: **proven**
- Optimization relevance: No
- Evidence: Argument: early return unless `pipen.workdir` is a CloudPath (123-125); compares old spec content with new mount-path content (136-143) and writes only on difference (145-146). Argued from code.
