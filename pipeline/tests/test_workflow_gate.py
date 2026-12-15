"""The publish workflow runs the test suite first, and a failing test stops the publish.

These tests only read .github/workflows/site.yml; they never write or use the network.
"""
from pathlib import Path

import pytest
import yaml

WORKFLOW = Path(__file__).resolve().parents[2] / ".github" / "workflows" / "site.yml"
TEST_CMD = "python -m pytest"
INSTALL_CMD = "pip install -r requirements-dev.txt"
RENDER_CMD = "python step07_render.py --out ../_site/index.html --csv ../_site/rtp-play-legendado.csv"


@pytest.fixture(scope="module")
def workflow():
    return yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def render(workflow):
    return workflow["jobs"]["render"]


@pytest.fixture(scope="module")
def steps(render):
    return render["steps"]


def run_of(step):
    return step.get("run", "") or ""


def uses_of(step):
    return step.get("uses", "") or ""


def index_where(steps, pred):
    hits = [i for i, s in enumerate(steps) if pred(s)]
    assert hits, "no matching step found"
    return hits[0]



def test_the_render_job_has_exactly_one_test_step(steps):
    assert sum(TEST_CMD in run_of(s) for s in steps) == 1


def test_the_test_step_is_named_run_the_tests(steps):
    step = steps[index_where(steps, lambda s: TEST_CMD in run_of(s))]
    assert step.get("name") == "Run the tests"


def test_the_render_job_installs_the_dev_requirements(steps):
    assert any(INSTALL_CMD in run_of(s) for s in steps)


def test_the_dev_requirements_are_installed_before_the_tests_run(steps):
    install = index_where(steps, lambda s: INSTALL_CMD in run_of(s))
    tests = index_where(steps, lambda s: TEST_CMD in run_of(s))
    assert install < tests


def test_the_old_bare_pip_install_requests_step_is_gone(steps):
    assert not any(run_of(s).strip() == "pip install requests" for s in steps)


def test_the_tests_run_after_python_is_set_up(steps):
    setup = index_where(steps, lambda s: uses_of(s).startswith("actions/setup-python"))
    tests = index_where(steps, lambda s: TEST_CMD in run_of(s))
    assert setup < tests


def test_the_tests_run_before_the_page_is_rendered(steps):
    tests = index_where(steps, lambda s: TEST_CMD in run_of(s))
    rendering = index_where(steps, lambda s: "step07_render.py" in run_of(s))
    assert tests < rendering


def test_the_tests_run_before_the_page_is_uploaded(steps):
    tests = index_where(steps, lambda s: TEST_CMD in run_of(s))
    upload = index_where(steps, lambda s: uses_of(s).startswith("actions/upload-pages-artifact"))
    assert tests < upload


def test_the_test_step_is_not_conditional(steps):
    step = steps[index_where(steps, lambda s: TEST_CMD in run_of(s))]
    assert "if" not in step


def test_a_failing_test_step_is_not_allowed_to_continue(steps):
    step = steps[index_where(steps, lambda s: TEST_CMD in run_of(s))]
    assert "continue-on-error" not in step


def test_the_test_step_does_not_swallow_failures(steps):
    run = run_of(steps[index_where(steps, lambda s: TEST_CMD in run_of(s))])
    assert "|| true" not in run
    assert "set +e" not in run


def test_the_render_job_as_a_whole_may_not_continue_on_error(render):
    assert "continue-on-error" not in render


def test_the_test_step_passes_no_secret_and_sets_no_env(steps):
    step = steps[index_where(steps, lambda s: TEST_CMD in run_of(s))]
    assert "env" not in step
    assert "secrets." not in str(step)


def test_the_test_step_runs_in_the_pipeline_folder(render, steps):
    step = steps[index_where(steps, lambda s: TEST_CMD in run_of(s))]
    assert render["defaults"]["run"]["working-directory"] == "pipeline"
    assert "working-directory" not in step


def test_the_dev_requirements_list_pyyaml_pytest_and_the_main_requirements():
    lines = [
        l.strip().lower()
        for l in (Path(__file__).resolve().parents[1] / "requirements-dev.txt")
        .read_text(encoding="utf-8").splitlines()
        if l.strip() and not l.strip().startswith("#")
    ]
    assert "-r requirements.txt" in lines
    assert any(l.startswith("pytest") for l in lines)
    assert any(l.startswith("pyyaml") for l in lines)


# Unchanged behaviour: these are expected to pass already, before the code exists.

def test_deploy_still_needs_a_successful_render(workflow):
    deploy = workflow["jobs"]["deploy"]
    assert "render" in deploy["needs"]
    assert "needs.render.result == 'success'" in deploy["if"]


def test_the_failure_notice_still_watches_render_and_deploy(workflow):
    job = workflow["jobs"]["notify-failure"]
    assert "render" in job["needs"] and "deploy" in job["needs"]
    assert str(job["if"]).strip() in ("failure()", "${{ failure() }}")


def test_the_render_step_still_builds_the_page_and_csv(steps):
    assert any(RENDER_CMD in run_of(s) for s in steps)


def test_the_workflow_still_has_its_five_jobs(workflow):
    assert set(workflow["jobs"]) == {"render", "classify", "stale-check", "notify-failure", "deploy"}


def test_the_site_address_is_unchanged(workflow):
    assert workflow["env"]["SITE_URL"] == "https://legendado.professorcdp.com"
