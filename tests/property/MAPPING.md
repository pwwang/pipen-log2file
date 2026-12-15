# Mapping: historical fixes to property tests

- **Repo:** pipen-log2file
- **Branch:** property-tests
- **Base:** origin/master
- **Command:** `/home/pwwang/github/pipen-log2file/.venv/bin/python -m pytest tests/property -p no:cacheprovider -o addopts="" -q`
- **Test count:** 6

Pre-fix verification is left to the parent run; status is `pending` for every test below.

## Test sections

### `tests/property/test_properties.py::test_rich_markup_filter_strips_tags_after_interpolation`

- **Invariant:** Stripping rich markup from a log record equals stripping rich markup from the fully interpolated message, with record args cleared, so markup introduced or closed by %-substitution is removed too.
- **Primary fix:** `07750bc2f3615d30530d39b23de8a5e5fa0c3526` (`pre_fix_commit`: `636f256f1e7deee8fd9fb8a149d9828b5e799fbb`)
- **Pre-fix buggy behaviour the test should expose:** The filter stripped rich tags only from `record.msg` before `%`-interpolation and left `record.args` untouched, so markup supplied or balanced by interpolation arguments survived in the formatted message.
- **Related commits:** `07750bc2f3615d30530d39b23de8a5e5fa0c3526`

### `tests/property/test_properties.py::test_proc_done_clears_statuses_without_duplicate_log_or_unawaited_coroutine`

- **Invariant:** Finishing a process clears job statuses, resets the update timer, detaches the xqute handler, and emits no duplicate status message or unawaited-coroutine warning.
- **Primary fix:** `a6e466085cd8a88e23ab85707ad3f83dde7d61cf` (`pre_fix_commit`: `d329f8da0377eeb92e37c2a2550274d07055332c`)
- **Pre-fix buggy behaviour the test should expose:** `on_proc_done` called the async `_log_job_statuses(proc, always=True)` without `await`, leaving an unawaited coroutine (and the potential duplicate status logging the fix removed).
- **Related commits:** `a6e466085cd8a88e23ab85707ad3f83dde7d61cf`

### `tests/property/test_properties.py::test_on_init_applies_missing_default_plugin_options`

- **Invariant:** `on_init` fills every missing log2file default plugin option while preserving all unrelated pre-existing plugin options and their values exactly.
- **Primary fix:** `ba8a1cf3bef5c73029f53261e6f3d6d620d60b34` (`pre_fix_commit`: `e84b4d10f3902b41c36822176c45650cd581c4d2`)
- **Pre-fix buggy behaviour the test should expose:** The default plugin options were defined in an `on_setup` hook rather than applied in `on_init`, so calling `on_init` left `log2file_xqute`, `log2file_xqute_level`, and `log2file_xqute_append` missing from `plugin_opts`.
- **Related commits:** `ba8a1cf3bef5c73029f53261e6f3d6d620d60b34`, `b83a028426a3a0a7829e2a24918ed39e14d0f4e5`

### `tests/property/test_properties.py::test_on_init_preserves_preset_plugin_options`

- **Invariant:** `on_init` uses pre-set log2file plugin options unchanged (configuration/command-line wins) and only supplies defaults for options that are absent.
- **Primary fix:** `b83a028426a3a0a7829e2a24918ed39e14d0f4e5` (`pre_fix_commit`: `f4887c5ebe01c720901d728bd8cbf54e4b39db0e`)
- **Pre-fix buggy behaviour the test should expose:** `on_init` assigned the three default options unconditionally, overwriting values already provided by configuration file or command line.
- **Related commits:** `b83a028426a3a0a7829e2a24918ed39e14d0f4e5`, `ba8a1cf3bef5c73029f53261e6f3d6d620d60b34`

### `tests/property/test_properties.py::test_latest_logfile_symlink_resolves_from_any_workdir_form`

- **Invariant:** `on_init` creates `run-latest.log` as a relative symlink that resolves to the current run logfile for both relative and absolute pipeline workdirs and varied pipeline names.
- **Primary fix:** `46f80b3d42f31a5d2af104b890153c9219086b83` (`pre_fix_commit`: `26f0d57e7cc2df81b61d100a51171e3491f51304`)
- **Pre-fix buggy behaviour the test should expose:** Symlink target computation called `relative_to` on a non-absolute logfile path against an absolute workdir, which fails for relative pipeline workdirs instead of creating the relative `run-latest.log` symlink.
- **Related commits:** `46f80b3d42f31a5d2af104b890153c9219086b83`

### `tests/property/test_properties.py::test_plugin_init_priority_defers_to_runtime_config_resolution`

- **Invariant:** The log2file plugin registers a high init priority (at least 1000) so `on_init` runs after runtime pipeline configuration plugins such as `pipen-args` resolve the pipeline name and workdir.
- **Primary fix:** `8b6997f4f135496893040dd752e1917695040ef6` (`pre_fix_commit`: `37052a6ffabb5fec5142336243c30bba7f191287`)
- **Pre-fix buggy behaviour the test should expose:** The plugin had no elevated priority, so its `on_init` could run before a runtime pipeline-name change (e.g. via `pipen-args`) was applied and create logs under the wrong working directory.
- **Related commits:** `8b6997f4f135496893040dd752e1917695040ef6`

## Per-commit table

| SHA | Date | Module | Subject | Test / reason |
| --- | --- | --- | --- | --- |
| `07750bc2f3615d30530d39b23de8a5e5fa0c3526` | 2025-12-09 | pipen_log2file.py | fix: improve rich tag removal in logging by handling message interpolation | `tests/property/test_properties.py::test_rich_markup_filter_strips_tags_after_interpolation` |
| `a6e466085cd8a88e23ab85707ad3f83dde7d61cf` | 2025-12-05 | pipen_log2file.py | fix: comment out potential duplicate logging in on_proc_done method | `tests/property/test_properties.py::test_proc_done_clears_statuses_without_duplicate_log_or_unawaited_coroutine` |
| `b83a028426a3a0a7829e2a24918ed39e14d0f4e5` | 2025-08-14 | pipen_log2file.py | fix: update default options for log2file plugin configuration to avoid overriding arguments passed by configuration file or command line | `tests/property/test_properties.py::test_on_init_preserves_preset_plugin_options` |
| `46f80b3d42f31a5d2af104b890153c9219086b83` | 2025-03-04 | pipen_log2file.py | fix: update symlink creation to use absolute path for logfile | `tests/property/test_properties.py::test_latest_logfile_symlink_resolves_from_any_workdir_form` |
| `8b6997f4f135496893040dd752e1917695040ef6` | 2023-07-24 | pipen_log2file.py | 🐛 Fix wrong working directory used when a different pipeline name passed via pipen-args (#1) | `tests/property/test_properties.py::test_plugin_init_priority_defers_to_runtime_config_resolution` |
| `ba8a1cf3bef5c73029f53261e6f3d6d620d60b34` | 2023-04-13 | pipen_log2file.py | 🐛 Fix default config values not working | `tests/property/test_properties.py::test_on_init_applies_missing_default_plugin_options` |

## Pre-fix verification (parent run)

Each test's `pre_fix_commit` was checked out in a temporary git worktree, `tests/property/` was copied there, and the test was run with the repository venv (`PYTHONPATH=<worktree>`). "failed" = an assertion failed on pre-fix code; "errored" = collection/import error because a symbol or API used by the test did not exist yet at the pre-fix commit. Raw results: `tests/property/verification.json`.

| test nodeid | pre-fix commit | result at pre-fix | observed |
|---|---|---|---|
| `tests/property/test_properties.py::test_rich_markup_filter_strips_tags_after_interpolation` | `636f256f1e7deee8fd9fb8a149d9828b5e799fbb` | errored at pre-fix | 1 error in 0.08s |
| `tests/property/test_properties.py::test_proc_done_clears_statuses_without_duplicate_log_or_unawaited_coroutine` | `d329f8da0377eeb92e37c2a2550274d07055332c` | errored at pre-fix | 1 error in 0.09s |
| `tests/property/test_properties.py::test_on_init_applies_missing_default_plugin_options` | `e84b4d10f3902b41c36822176c45650cd581c4d2` | failed (assertion) at pre-fix | 1 failed in 1.09s |
| `tests/property/test_properties.py::test_on_init_preserves_preset_plugin_options` | `f4887c5ebe01c720901d728bd8cbf54e4b39db0e` | errored at pre-fix | 1 error in 0.10s |
| `tests/property/test_properties.py::test_latest_logfile_symlink_resolves_from_any_workdir_form` | `26f0d57e7cc2df81b61d100a51171e3491f51304` | errored at pre-fix | 1 error in 0.15s |
| `tests/property/test_properties.py::test_plugin_init_priority_defers_to_runtime_config_resolution` | `37052a6ffabb5fec5142336243c30bba7f191287` | failed (assertion) at pre-fix | 1 failed in 0.20s |

Summary: 6 mapped tests; errored: 4, failed (assertion): 2.
