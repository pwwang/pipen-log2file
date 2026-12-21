# Property tests for pipen-log2file

These tests turn historical bug fixes in `pipen_log2file.py` into general
property-based invariants covering rich markup filtering, process-done
cleanup, plugin option defaults and preservation, logfile symlink resolution,
and plugin initialization priority.

Run from the worktree root:

```bash
/home/pwwang/github/pipen-log2file/.venv/bin/python -m pytest tests/property -p no:cacheprovider -o addopts="" -q
```

Hypothesis settings: `max_examples=50`, `deadline=None`, `database=None`, with
`HealthCheck.function_scoped_fixture` suppressed because `tmp_path` and
`monkeypatch` are used for isolated file operations inside generated inputs.
Tests are offline, deterministic, use no sleeps or network, and write only
under pytest `tmp_path`.
