"""P0-07：相依性解析。"""

from __future__ import annotations

import pytest
from conftest import file_info

from minecraft_tools.core.exceptions import DependencyError, ModrinthError
from minecraft_tools.services.dependency_resolver import resolve


def req(project=None, version=None, kind="required", file_name=None):
    return {"project_id": project, "version_id": version,
            "dependency_type": kind, "file_name": file_name}


def version(project, number="1", deps=(), **extra):
    data = {
        "id": f"{project}-{number}", "project_id": project, "version_number": number,
        "version_type": "release", "game_versions": ["1.0"], "loaders": ["fabric"],
        "date_published": number, "dependencies": list(deps),
        "files": [file_info(filename=f"{project}-{number}.jar")],
    }
    data.update(extra)
    return data


class Source:
    """每個專案的版本由新到舊排列。"""

    def __init__(self, *versions):
        self.all = list(versions)

    def get_project_versions(self, project, game_version, loaders):
        found = [v for v in self.all if v["project_id"] in (project, project.removesuffix("-slug"))]
        if not found:
            raise ModrinthError("404")
        return [v for v in found
                if game_version in v["game_versions"] and set(loaders) & set(v["loaders"])]

    def get_version(self, version_id):
        for item in self.all:
            if item["id"] == version_id:
                return item
        raise ModrinthError("404")

    def get_project_names(self, ids):
        return {i: i.upper() for i in ids}


def run(projects, *versions):
    return resolve(projects, "1.0", "fabric", source=Source(*versions))


def ids(resolution):
    return [m.version_id for m in resolution.mods]


def test_transitive_order_and_dedupe():
    result = run(["a", "b", "a", "a-slug"],
                 version("a", deps=[req("c")]), version("b", deps=[req("c")]),
                 version("c", deps=[req("d")]), version("d"))
    assert ids(result) == ["d-1", "c-1", "a-1", "b-1"]
    assert [m.required_by for m in result.mods] == ["C", "A", None, None]


def test_optional_and_embedded_ignored():
    result = run(["a"], version("a", deps=[req("x", kind="optional"), req("y", kind="embedded")]))
    assert ids(result) == ["a-1"]


def test_cycle_terminates():
    result = run(["a"], version("a", deps=[req("b")]), version("b", deps=[req("a")]))
    assert ids(result) == ["b-1", "a-1"]
    assert result.cycles == ["A → B → A"]


def test_self_dependency():
    assert ids(run(["a"], version("a", deps=[req("a")]))) == ["a-1"]


@pytest.mark.parametrize("dependency", [req("c", "c-1"), req(version="c-1")])
def test_pinned_version_used(dependency):
    result = run(["a"], version("a", deps=[dependency]), version("c", "2"), version("c", "1"))
    assert ids(result) == ["c-1", "a-1"]


@pytest.mark.parametrize("order", [["a", "b"], ["b", "a"]])
def test_pin_wins_over_latest_in_any_order(order):
    result = run(order, version("a", deps=[req("c")]), version("b", deps=[req("c", "c-1")]),
                 version("c", "2"), version("c", "1"))
    assert sorted(ids(result)) == ["a-1", "b-1", "c-1"]


@pytest.mark.parametrize("order", [["a", "b"], ["b", "a"], ["c", "a", "b"]])
def test_two_different_pins_conflict(order):
    with pytest.raises(DependencyError, match="版本衝突"):
        run(order, version("a", deps=[req("c", "c-1")]), version("b", deps=[req("c", "c-2")]),
            version("c", "2"), version("c", "1"))


@pytest.mark.parametrize("pinned", [
    {"game_versions": ["0.9"]}, {"loaders": ["forge"]}, {"version_type": "beta"}, {"files": []},
])
def test_incompatible_pin_rejected(pinned):
    with pytest.raises(DependencyError, match="指定版本"):
        run(["a"], version("a", deps=[req("c", "c-1")]), version("c", "2"),
            version("c", "1", **pinned))


@pytest.mark.parametrize("dependency, message", [
    (req("gone"), "gone"),
    (req(version="gone-1"), "gone-1"),
    (req(file_name="external.jar"), "external.jar"),
    (req("old"), "沒有支援"),
])
def test_missing_dependency(dependency, message):
    with pytest.raises(DependencyError, match=message) as info:
        run(["a"], version("a", deps=[dependency]), version("old", game_versions=["0.9"]))
    assert "相依路徑：A" in str(info.value)


@pytest.mark.parametrize("declared", [
    req("b", kind="incompatible"), req(version="b-1", kind="incompatible"),
])
@pytest.mark.parametrize("order", [["a", "b"], ["b", "a"]])
def test_declared_incompatibility(order, declared):
    with pytest.raises(DependencyError, match="不相容"):
        run(order, version("a", deps=[declared]), version("b"))


def test_incompatible_with_absent_mod_is_fine():
    assert ids(run(["a"], version("a", deps=[req("z", kind="incompatible")]))) == ["a-1"]


def test_same_filename_conflict():
    with pytest.raises(DependencyError, match="檔名衝突"):
        run(["a", "b"], version("a", files=[file_info(filename="x.jar")]),
            version("b", files=[file_info(filename="X.jar")]))


def test_malformed_data():
    with pytest.raises(DependencyError):
        run(["a"], {"project_id": "a", "version_type": "release", "game_versions": ["1.0"],
                    "loaders": ["fabric"], "files": [file_info()]})


def test_direct_request_after_dependency_is_marked_direct():
    result = run(["a", "c"], version("a", deps=[req("c")]), version("c"))
    assert [m.required_by for m in result.mods] == [None, None]


@pytest.mark.parametrize("roots", [["a", "b"], ["b", "a"], ["q", "a", "b"]])
@pytest.mark.parametrize("replacement", ["q-2", None])
def test_d8_discard_constraints_from_replaced_parent(roots, replacement):
    result = run(roots, version("a", deps=[req("q"), req("p")]),
                 version("b", deps=[req("p", "p-1")]),
                 version("p", "2", deps=[req("q", "q-1")]),
                 version("p", "1", deps=[req("q", replacement)]),
                 version("q", "2"), version("q", "1"))
    assert sorted(ids(result)) == ["a-1", "b-1", "p-1", "q-2"]


def test_d8_conflicting_pins_before_parent_replacement():
    result = run(["a", "b"], version("a", deps=[req("p"), req("q", "q-2")]),
                 version("b", deps=[req("p", "p-1")]),
                 version("p", "2", deps=[req("q", "q-1")]),
                 version("p", "1"), version("q", "2"), version("q", "1"))
    assert sorted(ids(result)) == ["a-1", "b-1", "p-1", "q-2"]


def test_d8_oscillating_pins_terminate():
    with pytest.raises(DependencyError, match="版本衝突"):
        run(["p"], version("p", "2", deps=[req("p", "p-1")]),
            version("p", "1", deps=[req("p", "p-2")]))
