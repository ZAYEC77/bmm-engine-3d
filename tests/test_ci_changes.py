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
    (['.github/workflows/build.yml'], 'ci-only'),
    (['tests/test_ci_changes.py'], 'ci-only'),
    (['docs/data.json'], 'full'),
    (['AGENTS.md'], 'full'),
    (['unknown.txt'], 'full'),
    ([], 'full'),
])
def test_classify(paths, expected):
    assert classify(paths) == expected


@pytest.mark.parametrize('paths,expected', [
    (['README.md'], 'ci-only'),
    (['viewer/template.html'], 'frontend'),
    (['.github/actions/setup-cad/action.yml', 'scripts/ci_local_env.py'], 'ci-only'),
    (['models/build.py', '.github/workflows/build.yml'], 'full'),
    (['requirements.txt'], 'full'),
    (['unknown.txt'], 'full'),
    ([], 'full'),
])
def test_main_routing(paths, expected):
    assert classify(paths, 'push') == expected


def test_manual_full():
    assert classify(['README.md'], 'workflow_dispatch') == 'full'


def test_preview_keeps_artifacts():
    assert classify(['README.md'], head_ref='feat/viewer-drawer') == 'full'
