import pytest
from hypothesis import given, settings, strategies as st

import pipen_log2file


def test_remove_rich_tags():
    assert pipen_log2file._remove_rich_tags("[bold]hello[/bold] world") == "hello world"
    assert pipen_log2file._remove_rich_tags("[red]x[/red]") == "x"
    assert pipen_log2file._remove_rich_tags("plain") == "plain"


@given(st.text(alphabet="abc123", max_size=20))
@settings(max_examples=100, deadline=None)
def test_remove_rich_tags_identity_for_plain_text(text):
    assert pipen_log2file._remove_rich_tags(text) == text


@pytest.mark.xfail(strict=True, reason=(
    "_remove_rich_tags is not idempotent on unclosed/malformed bracket text: "
    "'[/[/]]' contains '[/]' after one pass, which the second pass drops "
    "to ''. Repeated filtering of the same record can change the message."
))
def test_remove_rich_tags_idempotent_on_bracket_text():
    text = "[/[/]]"
    once = pipen_log2file._remove_rich_tags(text)
    assert pipen_log2file._remove_rich_tags(once) == once


def test_job_status_transitions_exclusive():
    plugin = pipen_log2file.PipenLog2FilePlugin()
    plugin._update_job_statuses(3, "init")
    assert plugin._job_statuses["init"] == [3]
    plugin._update_job_statuses(3, "running")
    plugin._update_job_statuses(3, "succeeded")
    plugin._update_job_statuses(3, "cached")
    holders = [st for st, lst in plugin._job_statuses.items() if 3 in lst]
    assert holders == ["cached"]
