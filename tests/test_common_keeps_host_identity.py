"""An update must not reset the hostname or timezone of an installed host.

The in-app update runs `site.yml --tags common` without the `-e` variables the
install used, so `common`'s defaults (`xiNAS-<HWKEY>`, Europe/Amsterdam) would
replace a name given to `autoinstall.sh --hostname` and a timezone the operator
chose. Contract: docs/Installer/spec.md §3.1 "Hostname and timezone on an
installed host".

The `when:` expressions are evaluated with Jinja2, so the tests check what each
task decides, not how the condition is spelled.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

jinja2 = pytest.importorskip("jinja2")

REPO = Path(__file__).resolve().parents[1]
ROLE = REPO / "collection/roles/common"
UNIT = "/etc/systemd/system/xinas-api.service"
GENERATED_HOSTNAME_TASKS = (
    "Ensure keys directory exists",
    "Retrieve xiRAID hardware key",
    "Cache hardware key for future use",
    "Fall back to cached hardware key",
    "Set hwkey fact from cache",
    "Set default hostname fact",
)


def _tasks() -> list[dict]:
    return yaml.safe_load((ROLE / "tasks/main.yml").read_text())


def _defaults() -> dict:
    return yaml.safe_load((ROLE / "defaults/main.yml").read_text())


def _task(name: str) -> dict:
    return next(t for t in _tasks() if t["name"] == name)


def _runs(name: str, *, installed: bool, **overrides) -> bool:
    when = _task(name).get("when", [])
    context = {
        **_defaults(),
        "common_installed_unit": {"stat": {"exists": installed}},
        **overrides,
    }
    env = jinja2.Environment(undefined=jinja2.StrictUndefined)
    # all() stops at the first false condition, as Ansible does.
    return all(
        env.compile_expression(str(c), undefined_to_none=False)(**context)
        for c in (when if isinstance(when, list) else [when])
    )


@pytest.mark.parametrize(
    ("task", "variable"),
    [("Set system hostname", "xinas_hostname"), ("Set timezone", "common_timezone")],
)
def test_default_applies_only_to_a_fresh_install(task, variable):
    assert _runs(task, installed=False)
    assert not _runs(task, installed=True)
    assert _runs(task, installed=True, **{variable: "explicit"})
    assert _runs(task, installed=False, **{variable: "explicit"})


@pytest.mark.parametrize("task", GENERATED_HOSTNAME_TASKS)
def test_installed_host_generates_no_hostname(task):
    assert not _runs(task, installed=True)


def test_timezone_value_prefers_the_explicit_setting():
    name = _task("Set timezone")["community.general.timezone"]["name"]
    template = jinja2.Environment(undefined=jinja2.StrictUndefined).from_string(name)
    assert template.render(**_defaults()) == "Europe/Amsterdam"
    assert template.render(**{**_defaults(), "common_timezone": "UTC"}) == "UTC"


def test_installed_check_runs_first_under_both_narrow_tags():
    names = [t["name"] for t in _tasks()]
    idx = next(i for i, t in enumerate(_tasks()) if t.get("register") == "common_installed_unit")
    check = _tasks()[idx]
    assert check["ansible.builtin.stat"]["path"] == UNIT
    assert {"timezone", "hostname"} <= set(check["tags"])
    assert idx < min(names.index("Set timezone"), names.index(GENERATED_HOSTNAME_TASKS[0]))


def test_marker_unit_is_installed_after_common_and_removed_on_uninstall():
    roles = yaml.safe_load((REPO / "playbooks/site.yml").read_text())[0]["roles"]
    order = [r["role"] for r in roles]
    assert order.index("common") < order.index("xinas_api")
    assert UNIT in (REPO / "collection/roles/xinas_api/tasks/main.yml").read_text()
    uninstall = REPO / "collection/roles/xinas_uninstall/tasks/50_remove_services.yml"
    assert UNIT in uninstall.read_text()
