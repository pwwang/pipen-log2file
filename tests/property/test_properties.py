"""Property-based tests for pipen-log2file historical fix invariants.

Each test encodes a general invariant restored by one historical fix commit,
using Hypothesis to explore rich input spaces rather than replaying a single
reported example.
"""

from __future__ import annotations

import asyncio
import gc
import itertools
import logging
import sys
import warnings
from pathlib import Path
from types import SimpleNamespace

from hypothesis import HealthCheck, given, settings, strategies as st
import pytest

import pipen_log2file as mod


SETTINGS = settings(
    max_examples=50,
    deadline=None,
    database=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)
_counter = itertools.count()


class PluginOpts(dict):
    """Dict supporting both attribute-style (legacy) and mapping-style access."""

    def __getattr__(self, key):
        try:
            return self[key]
        except KeyError as exc:
            raise AttributeError(key) from exc

    def __setattr__(self, key, value):
        self[key] = value


def _make_pipen(workdir, name="Pipeline", plugin_opts=None):
    opts = PluginOpts() if plugin_opts is None else PluginOpts(plugin_opts)
    return SimpleNamespace(
        name=name,
        config=SimpleNamespace(plugin_opts=opts),
        workdir=Path(workdir),
        _kwargs={},
    )


def _cleanup_plugin(plugin):
    handler = getattr(plugin, "_handler", None)
    if handler is not None:
        for lname in list(logging.root.manager.loggerDict):
            if lname.startswith("pipen."):
                lgr = logging.getLogger(lname)
                if handler in lgr.handlers:
                    lgr.removeHandler(handler)
        try:
            handler.close()
        except Exception:
            pass
        plugin._handler = None


# ---------------------------------------------------------------------------
# 07750bc: rich tag removal must happen on the interpolated message
# ---------------------------------------------------------------------------

_PLAIN = st.text(
    alphabet=st.characters(
        blacklist_categories=("Cs",), blacklist_characters="[]\n\r%"
    ),
    max_size=10,
)
_MARKUP = st.sampled_from(
    [
        "[bold]",
        "[/bold]",
        "[red]tag[/red]",
        "[italic cyan]",
        "[link=https://example.com]text[/link]",
        "[/red]",
    ]
)


@SETTINGS
@given(
    prefix=_PLAIN,
    style=st.sampled_from(["bold", "red", "bold cyan", "italic"]),
    payload=st.lists(st.one_of(_PLAIN, _MARKUP), max_size=4).map("".join),
)
def test_rich_markup_filter_strips_tags_after_interpolation(prefix, style, payload):
    template = f"{prefix}[{style}]%s[/{style}]"
    record = logging.LogRecord(
        "pipen.test",
        logging.INFO,
        __file__,
        1,
        template,
        (payload,),
        None,
    )
    full_message = template % (payload,)
    expected = mod._remove_rich_tags(full_message)

    filt = mod._RemoveRichMarkupFilter()
    assert filt.filter(record) is True
    # Message after filtering must equal stripping rich tags from the fully
    # interpolated message, even when the argument introduces markup itself.
    assert record.getMessage() == expected
    # The filter must materialize the formatted message and drop stale args.
    assert not record.args

    # No-argument records keep the same stripping contract.
    plain = logging.LogRecord(
        "pipen.test", logging.INFO, __file__, 1, full_message, (), None
    )
    assert filt.filter(plain) is True
    assert plain.getMessage() == expected


# ---------------------------------------------------------------------------
# a6e4660: on_proc_done must not log duplicate job statuses / leak coroutine
# ---------------------------------------------------------------------------

_STATUS_KEYS = (
    "init",
    "submitted",
    "queued",
    "running",
    "killed",
    "succeeded",
    "failed",
    "cached",
)


@SETTINGS
@given(
    statuses=st.dictionaries(
        st.sampled_from(_STATUS_KEYS),
        st.lists(st.integers(min_value=0, max_value=99), unique=True, max_size=4),
        max_size=len(_STATUS_KEYS),
    )
)
def test_proc_done_clears_statuses_without_duplicate_log_or_unawaited_coroutine(
    statuses,
):
    plugin = mod.PipenLog2FilePlugin()
    for key, vals in statuses.items():
        plugin._job_statuses[key] = list(vals)
    plugin._last_update_time = 123.45

    captured = []

    class CaptureHandler(logging.Handler):
        def emit(self, record):
            captured.append(record)

    handler = CaptureHandler()
    plugin._handler = handler

    xqute_handler = logging.Handler()
    plugin._xqute_handler = xqute_handler
    mod.xqute_logger.addHandler(xqute_handler)

    proc = SimpleNamespace(name="Proc0")
    try:
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            asyncio.run(plugin.on_proc_done(proc, True))
            gc.collect()

        unawaited = [
            w
            for w in caught
            if issubclass(w.category, RuntimeWarning)
            and "was never awaited" in str(w.message)
        ]
        assert unawaited == []
        # on_proc_done resets state and emits no duplicate status lines.
        assert captured == []
        assert all(len(v) == 0 for v in plugin._job_statuses.values())
        assert plugin._last_update_time == 0.0
        assert xqute_handler not in mod.xqute_logger.handlers
        assert plugin._xqute_handler is None
    finally:
        if xqute_handler in mod.xqute_logger.handlers:
            mod.xqute_logger.removeHandler(xqute_handler)
        xqute_handler.close()
        handler.close()
        plugin._handler = None


# ---------------------------------------------------------------------------
# ba8a1cf: defaults are applied during on_init when options are absent
# ---------------------------------------------------------------------------

_DEFAULT_OPTIONS = {
    "log2file_xqute": True,
    "log2file_xqute_level": "INFO",
    "log2file_xqute_append": False,
}

_OPTION_KEYS = tuple(_DEFAULT_OPTIONS)
_EXTRA_KEYS = st.text(
    alphabet=st.characters(blacklist_categories=("Cs",), blacklist_characters="\n\r"),
    max_size=6,
)
_EXTRA_VALUES = st.one_of(
    st.none(),
    st.booleans(),
    st.integers(min_value=-(10**6), max_value=10**6),
    st.text(max_size=6),
    st.lists(st.integers(min_value=0, max_value=9), max_size=3),
    st.dictionaries(st.text(max_size=4), st.integers(min_value=0, max_value=9), max_size=2),
)


@SETTINGS
@given(
    extra=st.dictionaries(_EXTRA_KEYS, _EXTRA_VALUES, max_size=4).filter(
        lambda d: not (set(d) & set(_OPTION_KEYS))
    )
)
def test_on_init_applies_missing_default_plugin_options(tmp_path, monkeypatch, extra):
    monkeypatch.setattr(sys, "argv", ["pytest"])
    workdir = tmp_path / f"w-{next(_counter)}"
    pipen = _make_pipen(workdir, plugin_opts=dict(extra))
    plugin = mod.PipenLog2FilePlugin()
    try:
        asyncio.run(plugin.on_init(pipen))
        opts = pipen.config.plugin_opts
        for key, default in _DEFAULT_OPTIONS.items():
            assert key in opts
            assert opts[key] == default
        # Unrelated pre-existing options and values are preserved without loss.
        for key, value in extra.items():
            assert opts[key] == value
    finally:
        _cleanup_plugin(plugin)


# ---------------------------------------------------------------------------
# b83a028: defaults must not overwrite user-configured options
# ---------------------------------------------------------------------------


@SETTINGS
@given(
    present=st.sets(st.sampled_from(_OPTION_KEYS), min_size=1, max_size=3),
    xqute=st.booleans(),
    level=st.sampled_from(["DEBUG", "WARNING", "ERROR", "info"]),
    append=st.booleans(),
)
def test_on_init_preserves_preset_plugin_options(
    tmp_path, monkeypatch, present, xqute, level, append
):
    monkeypatch.setattr(sys, "argv", ["pytest"])
    values = {
        "log2file_xqute": xqute,
        "log2file_xqute_level": level,
        "log2file_xqute_append": append,
    }
    initial = {key: values[key] for key in present}
    workdir = tmp_path / f"w-{next(_counter)}"
    pipen = _make_pipen(workdir, plugin_opts=initial)
    plugin = mod.PipenLog2FilePlugin()
    try:
        asyncio.run(plugin.on_init(pipen))
        opts = pipen.config.plugin_opts
        for key, default in _DEFAULT_OPTIONS.items():
            if key in initial:
                # Configured / command-line value wins over the default.
                assert opts[key] == initial[key]
            else:
                assert key in opts
                assert opts[key] == default
    finally:
        _cleanup_plugin(plugin)


# ---------------------------------------------------------------------------
# 46f80b3: latest_logfile symlink must resolve for relative and absolute dirs
# ---------------------------------------------------------------------------


@SETTINGS
@given(
    use_relative=st.booleans(),
    name=st.from_regex(r"[A-Za-z][A-Za-z0-9_-]{0,6}", fullmatch=True),
)
def test_latest_logfile_symlink_resolves_from_any_workdir_form(
    tmp_path, monkeypatch, use_relative, name
):
    monkeypatch.setattr(sys, "argv", ["pytest"])
    monkeypatch.chdir(tmp_path)
    idx = next(_counter)
    base = Path(f"rel-{idx}") if use_relative else tmp_path / f"abs-{idx}"
    workdir = base / name
    pipen = _make_pipen(workdir, name=name)
    plugin = mod.PipenLog2FilePlugin()
    try:
        asyncio.run(plugin.on_init(pipen))
        latest = Path(str(plugin.latest_logfile))
        logfile = Path(str(plugin.logfile))
        assert latest.is_symlink()
        target = latest.readlink()
        # Symlink must be relative to its own directory and resolve to logfile.
        assert not target.is_absolute()
        assert (latest.parent / target).resolve() == logfile.resolve()
        assert latest.exists()
    finally:
        _cleanup_plugin(plugin)


# ---------------------------------------------------------------------------
# 8b6997f: high plugin init priority defers to config plugins (e.g. pipen-args)
# ---------------------------------------------------------------------------


def test_plugin_init_priority_defers_to_runtime_config_resolution():
    priority = getattr(mod.PipenLog2FilePlugin, "priority", None)
    assert isinstance(priority, int)
    assert priority >= 1000
