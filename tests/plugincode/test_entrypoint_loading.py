#
# Copyright (c) nexB Inc. and others. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
# See http://www.apache.org/licenses/LICENSE-2.0 for the license text.
# See https://github.com/aboutcode-org/plugincode for support or download.
# See https://aboutcode.org for more information about nexB OSS projects.

import importlib
import sys
import textwrap

import pytest

import plugincode
from plugincode import HookimplMarker
from plugincode import HookspecMarker
from plugincode import PlugincodeError
from plugincode import PluginManager
from plugincode import load_entrypoint_classes
from plugincode import pre_scan

GROUP = "plugincode_test_group"


@pytest.fixture
def entrypoints(tmp_path, monkeypatch):
    """
    Return a function that creates fake installed distributions on sys.path.
    Each call takes a distribution name, the source of a plugin module and a
    list of "name = module:Class" entry point lines.
    """
    monkeypatch.syspath_prepend(str(tmp_path))
    created = []

    def make(dist_name, module_source, lines):
        module_name = dist_name + "_mod"
        (tmp_path / (module_name + ".py")).write_text(textwrap.dedent(module_source))
        dist_info = tmp_path / (dist_name + "-1.0.dist-info")
        dist_info.mkdir()
        (dist_info / "METADATA").write_text(
            f"Metadata-Version: 2.1\nName: {dist_name}\nVersion: 1.0\n"
        )
        entries = "\n".join(lines).format(module=module_name)
        (dist_info / "entry_points.txt").write_text(f"[{GROUP}]\n{entries}\n")
        created.append(module_name)
        return module_name

    yield make
    for module_name in created:
        sys.modules.pop(module_name, None)
    importlib.invalidate_caches()


def test_hook_markers_return_the_decorated_object_unchanged():
    spec = HookspecMarker("stage")
    impl = HookimplMarker(project_name="stage")

    @spec
    class A:
        pass

    @impl(tryfirst=True)
    class B:
        pass

    @spec(firstresult=True)
    def c():
        return 1

    assert A.__name__ == "A"
    assert B.__name__ == "B"
    assert c() == 1


def test_pre_scan_stage_can_be_set_up_without_hooks():
    assert pre_scan.pre_scan_plugins.setup() is not None


def test_load_entrypoint_classes_returns_name_and_loaded_object(entrypoints):
    module = entrypoints(
        "plugin_one",
        """
        class One:
            pass
        """,
        ["one = {module}:One"],
    )
    loaded = dict(load_entrypoint_classes(GROUP))
    assert list(loaded) == ["one"]
    assert loaded["one"].__module__ == module


def test_load_entrypoint_classes_keeps_the_first_entry_point_for_a_name(entrypoints):
    entrypoints("plugin_a", "class Plugin:\n    origin = 'a'\n", ["same = {module}:Plugin"])
    entrypoints("plugin_b", "class Plugin:\n    origin = 'b'\n", ["same = {module}:Plugin"])
    loaded = load_entrypoint_classes(GROUP)
    assert len(loaded) == 1
    assert loaded[0][0] == "same"
    assert loaded[0][1].origin in ("a", "b")


def test_load_entrypoint_classes_raises_when_an_entry_point_cannot_be_loaded(entrypoints):
    entrypoints("plugin_bad", "class Plugin:\n    pass\n", ["bad = {module}_missing:Plugin"])
    with pytest.raises(ImportError):
        load_entrypoint_classes(GROUP)


def make_manager(base_class):
    return PluginManager(
        stage="test_stage",
        module_qname=__name__,
        entrypoint=GROUP,
        plugin_base_class=base_class,
    )


def test_plugin_manager_setup_loads_plugins_and_sets_stage_and_name(entrypoints):
    entrypoints(
        "plugin_ok",
        """
        from plugincode import CodebasePlugin

        class Second(CodebasePlugin):
            sort_order = 20

        class First(CodebasePlugin):
            sort_order = 10
        """,
        ["second = {module}:Second", "first = {module}:First"],
    )
    manager = make_manager(plugincode.CodebasePlugin)
    classes, options = manager.setup()
    assert [c.name for c in classes] == ["first", "second"]
    assert all(c.stage == "test_stage" for c in classes)
    assert options == []
    assert manager.setup() is None
    PluginManager.managers.pop("test_stage", None)


def test_plugin_manager_setup_rejects_a_plugin_not_extending_the_base_class(entrypoints):
    entrypoints("plugin_wrong", "class NotAPlugin:\n    pass\n", ["wrong = {module}:NotAPlugin"])
    manager = make_manager(plugincode.CodebasePlugin)
    with pytest.raises(PlugincodeError, match="must extend"):
        manager.setup()
    PluginManager.managers.pop("test_stage", None)
