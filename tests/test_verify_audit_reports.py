"""Tests for fail-closed equivalence report orchestration."""
import json
from pathlib import Path
from unittest.mock import patch

import pytest

from scripts.verify_audit_reports import verify


def write_reports(directory):
    for name in ('reference','sharded','cold','warm'):
        (directory/f'{name}.json').write_text(json.dumps({'name':name}))


def test_all_candidates_compared(tmp_path):
    write_reports(tmp_path)
    with patch('scripts.verify_audit_reports.compare') as compare:
        verify(tmp_path)
    assert [call.args for call in compare.call_args_list]==[
        ({'name':'reference'},{'name':name}) for name in ('sharded','cold','warm')
    ]


@pytest.mark.parametrize('name',['reference','sharded','cold','warm'])
def test_missing_report_fails(tmp_path,name):
    write_reports(tmp_path)
    (tmp_path/f'{name}.json').unlink()
    with patch('scripts.verify_audit_reports.compare'), pytest.raises(FileNotFoundError):
        verify(tmp_path)


def test_mismatch_fails(tmp_path):
    write_reports(tmp_path)
    with patch('scripts.verify_audit_reports.compare',side_effect=AssertionError), pytest.raises(AssertionError):
        verify(tmp_path)
