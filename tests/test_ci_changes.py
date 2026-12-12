import pytest
from scripts.ci_changes import classify


@pytest.mark.parametrize('paths,expected', [
    (['docs/layout-verification.md'], 'docs'),
    (['README.md', 'docs/head.md'], 'docs'),
    (['viewer/template.html'], 'frontend'),
    (['viewer/template.html', 'docs/head.md'], 'frontend'),
    (['models/build.py', 'viewer/template.html'], 'full'),
    (['specs/bmm-parts.json'], 'full'),
    (['scripts/render_viewer.py'], 'full'),
    (['.github/workflows/build.yml'], 'full'),
    (['tests/test_ci_changes.py'], 'full'),
    (['docs/data.json'], 'full'),
    (['AGENTS.md'], 'full'),
    (['unknown.txt'], 'full'),
    ([], 'full'),
])
def test_classify(paths, expected):
    assert classify(paths) == expected


@pytest.mark.parametrize('event', ['push', 'workflow_dispatch'])
def test_main_and_manual_full(event):
    assert classify(['README.md'], event) == 'full'


def test_preview_keeps_artifacts():
    assert classify(['README.md'], head_ref='feat/viewer-drawer') == 'full'
