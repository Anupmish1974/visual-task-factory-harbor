"""Ground-truth metrics extracted from real source via `ast` (no hand-typed numbers)."""
from __future__ import annotations

import ast
from dataclasses import dataclass, asdict
from pathlib import Path


@dataclass(frozen=True)
class ModuleMetrics:
    name: str                 # e.g. "core.py"
    loc: int                  # physical lines, == `wc -l` for newline-terminated files
    functions: int            # public top-level functions
    classes: int              # public top-level classes
    imports: tuple[str, ...]  # sibling modules imported anywhere in the file (sorted file names)

    @property
    def symbols(self) -> int:
        return self.functions + self.classes

    def to_json(self) -> dict:
        d = asdict(self)
        d["symbols"] = self.symbols
        d["imports"] = list(self.imports)
        return d


def _sibling_imports(tree: ast.AST, own_stem: str, stems: set[str], package: str) -> tuple[str, ...]:
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            if node.level == 1:                      # from .x import y   /   from . import x
                if node.module:
                    found.add(node.module.split(".")[0])
                else:
                    found.update(a.name for a in node.names)
            elif node.level == 0 and node.module and node.module.split(".")[0] == package:
                parts = node.module.split(".")       # from click.x import y
                if len(parts) > 1:
                    found.add(parts[1])
                else:
                    found.update(a.name for a in node.names)
        elif isinstance(node, ast.Import):
            for a in node.names:                     # import click.x
                parts = a.name.split(".")
                if parts[0] == package and len(parts) > 1:
                    found.add(parts[1])
    found = (found & stems) - {own_stem}
    return tuple(sorted(f"{s}.py" for s in found))


def extract(repo: Path, package_dir: str, package: str) -> list[ModuleMetrics]:
    src = Path(repo) / package_dir
    files = sorted(src.glob("*.py"))
    stems = {p.stem for p in files}
    out: list[ModuleMetrics] = []
    for p in files:
        text = p.read_text(encoding="utf-8")
        tree = ast.parse(text)
        funcs = sum(isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and not n.name.startswith("_") for n in tree.body)
        classes = sum(isinstance(n, ast.ClassDef) and not n.name.startswith("_") for n in tree.body)
        out.append(ModuleMetrics(p.name, len(text.splitlines()), funcs, classes, _sibling_imports(tree, p.stem, stems, package)))
    return out
