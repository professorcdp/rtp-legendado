"""The classify mode is gone from the publish workflow (slice 2-01, decision 0012).

These tests only read files; they never write or use the network.
"""
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = ROOT / ".github" / "workflows" / "site.yml"
PUSH_HALF = "github.event_name == 'push' && startsWith(github.event.head_commit.message, 'Weekly rebuild of the list (')"


@pytest.fixture(scope="module")
def raw():
    return WORKFLOW.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def workflow(raw):
    return yaml.safe_load(raw)


@pytest.fixture(scope="module")
def triggers(workflow):
    # PyYAML reads the top-level key `on` as the boolean True.
    return workflow[True]


def test_the_workflow_has_exactly_the_four_jobs_and_no_classify_job(workflow):
    assert "classify" not in workflow["jobs"]
    assert set(workflow["jobs"]) == {"render", "stale-check", "notify-failure", "deploy"}


def test_a_hand_run_is_still_possible(triggers):
    assert "workflow_dispatch" in triggers


def test_a_hand_run_asks_for_no_inputs(triggers):
    wd = triggers["workflow_dispatch"]
    if wd is None:
        return
    assert isinstance(wd, dict)
    assert not wd.get("inputs")


def test_the_push_trigger_is_unchanged(triggers):
    push = triggers["push"]
    assert push["branches"] == ["main"]
    assert push["paths"] == ["pipeline/data/**"]


def test_the_weekly_schedule_is_unchanged(triggers):
    assert triggers["schedule"] == [{"cron": "17 12 * * 3"}]


def test_render_still_runs_after_the_weekly_rebuild_push(workflow):
    assert PUSH_HALF in workflow["jobs"]["render"]["if"]


def test_render_runs_on_any_hand_run(workflow):
    cond = workflow["jobs"]["render"]["if"]
    assert "github.event_name == 'workflow_dispatch'" in cond


def test_render_condition_no_longer_looks_at_inputs(workflow):
    assert "inputs" not in workflow["jobs"]["render"]["if"]


def test_the_workflow_may_only_read_the_repository(workflow):
    assert workflow["permissions"] == {
        "contents": "read",
        "issues": "write",
        "pages": "write",
        "id-token": "write",
    }


def test_no_job_sets_its_own_permissions(workflow):
    assert [n for n, j in workflow["jobs"].items() if "permissions" in j] == []


@pytest.mark.parametrize(
    "word", ["classify", "ANTHROPIC_API_KEY", "recheck_unsure", "inputs.", "secrets."]
)
def test_the_workflow_text_never_mentions(raw, word):
    assert word.lower() not in raw.lower() if word == "classify" else word not in raw


def test_no_step_commits_or_pushes_to_the_repository(workflow):
    bad = []
    for name, job in workflow["jobs"].items():
        for step in job.get("steps", []):
            run = step.get("run", "") or ""
            if "git push" in run or "git commit" in run:
                bad.append(name)
    assert bad == []


def test_the_classify_step_itself_still_exists_in_the_repository():
    assert (ROOT / "pipeline" / "step05d_classify.py").is_file()
