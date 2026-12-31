"""Arithmetic the map is made by must give the same bits on every machine of one kind (M316, docs/platforms.md).

The map is generated: terrain, routes, streets. A value that differs in its last digit between two machines is
harmless until a decision hangs on it (which of two near-equal paths is cheaper, which of two equal distances comes
first), and then the two machines draw different roads. M316 traced what set a Linux build on ARM apart from one on
x86 (the deployed one) to three things in this code, and each is now refused here:

- numpy's hypot, and the BLAS and LAPACK behind `@`, np.dot, np.matmul, numpy.linalg, np.cov and their kin: written
  separately for each processor. Use grid.hypot and grid.dot, which only multiply, add and take roots.
- np.argsort without kind="stable" (and argpartition, partition): equal keys come out in an order that depends on the
  processor's sort. Ask for the stable sort, which keeps equal keys in the order they stood in.

The check reads the syntax tree, not the spelling: an attribute of numpy under whatever name the module imports it
by, a method call (`a.dot(b)`), the `@` operator however it is spaced, and it refuses the imports that would hide a
call from it (`from numpy import …`, scipy.linalg; __import__ and importlib are refused where imports are read,
cache.imports). What it cannot see is a refused routine reached through another library's own code; the record of
the Linux build (atlas/linux.py) is what catches a map that came out otherwise.

What is left between machines is the C library's exp, sin, pow … and the compiler GEOS was built with: the same on
every Linux of one library version, different on macOS. That is why the deployed build is made on Linux and a Mac
checks against the record of it (atlas/linux.py)."""
from __future__ import annotations

import ast

from . import cache

HYPOT = "numpy's hypot differs in the last digit between processors: grid.hypot"
BLAS = "BLAS and LAPACK differ in the last digit between processors: grid.dot, or the sum written out"
SORT = "an unstable sort orders equal keys by the processor: argsort(…, kind=\"stable\")"
# attributes of numpy that are refused, and why
REFUSED = {"hypot": HYPOT, **dict.fromkeys(("dot", "vdot", "inner", "matmul", "tensordot", "einsum", "cov", "corrcoef", "polyfit", "linalg",
                                             "convolve", "correlate"), BLAS),
           **dict.fromkeys(("argpartition", "partition"), "a partition orders equal keys by the processor: a stable sort")}
METHODS = ("dot", "vdot", "matmul", "inner")  # a.dot(b) is the same BLAS as np.dot(a, b)
EXEMPT = ("numerics", "trace")  # trace only digests what the stages made


def _faults(tree: ast.Module) -> list[tuple[int, str]]:
    numpy = {a.asname or a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names if a.name == "numpy"}
    out: list[tuple[int, str]] = []
    for n in ast.walk(tree):
        if isinstance(n, ast.ImportFrom) and (n.module or "").split(".")[0] == "numpy":
            out.append((n.lineno, "`from numpy import …` hides what is called from this check: import numpy as np, and write np.<name>"))
        elif isinstance(n, (ast.Import, ast.ImportFrom)) and any(
                x == "scipy.linalg" or x.startswith("scipy.linalg.") for x in
                ([a.name for a in n.names] if isinstance(n, ast.Import) else [f"{n.module}.{a.name}" for a in n.names] + [n.module or ""])):
            out.append((n.lineno, BLAS))
        elif isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id in numpy and n.attr in REFUSED:
            out.append((n.lineno, REFUSED[n.attr]))
        elif isinstance(n, (ast.BinOp, ast.AugAssign)) and isinstance(n.op, ast.MatMult):
            out.append((n.lineno, "`@` is BLAS, which differs in the last digit between processors: grid.dot, or the sum written out"))
        elif isinstance(n, ast.Call):
            name = n.func.attr if isinstance(n.func, ast.Attribute) else n.func.id if isinstance(n.func, ast.Name) else None
            of_numpy = isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name) and n.func.value.id in numpy
            if name in METHODS and isinstance(n.func, ast.Attribute) and not of_numpy:
                out.append((n.lineno, BLAS))
            elif name == "argsort" and not any(k.arg == "kind" and isinstance(k.value, ast.Constant) and k.value.value == "stable" for k in n.keywords):
                out.append((n.lineno, SORT))
    return sorted(set(out))


def errors() -> list[str]:
    """Each refused call in a module the map stage can run (cache.modules_of): file, line, why."""
    return [f"pipeline/atlas/{mod}.py:{line}: {why}" for mod in cache.modules_of("mapstage") if mod not in EXEMPT
            for line, why in _faults(cache.imports(mod)[0])]
