"""依賴方向：下層不得匯入上層。"""

from __future__ import annotations

import ast

import pytest
from conftest import ROOT

PKG = ROOT / "src" / "minecraft_tools"
FORBIDDEN = {
    "models": {"core", "providers", "services", "infrastructure", "cli"},
    "core": {"providers", "services", "infrastructure", "cli"},
    "infrastructure": {"providers", "services", "cli"},
    "providers": {"services", "cli"},
    "services": {"cli"},
}


@pytest.mark.parametrize("layer", sorted(FORBIDDEN))
def test_layer_imports(layer):
    for path in (PKG / layer).glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.ImportFrom) and node.level == 2 and node.module:
                assert node.module.split(".")[0] not in FORBIDDEN[layer], (path.name, node.module)
