from __future__ import annotations

import ast


ALLOWED_IMPORTS = {
    "os",
    "json",
    "pathlib",
    "typing",
    "csv",
    "math",
    "collections",
    "xml",
    "PIL",
    "shutil",
}
BLOCKED_IMPORTS = {"subprocess", "socket", "requests", "urllib", "pickle"}
BLOCKED_CALLS = {"eval", "exec", "compile", "__import__"}
BLOCKED_ATTR_CALLS = {
    ("os", "system"),
    ("shutil", "rmtree"),
}
BLOCKED_PATH_FRAGMENTS = ("/etc", "/root", "/home", "C:\\Windows", "C:/Windows")


def check_python_code(code: str) -> dict[str, object]:
    blocked: list[str] = []
    warnings: list[str] = []
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        return {"passed": False, "blocked_items": [f"syntax-error: {exc}"], "warnings": warnings}

    if not has_convert_entrypoint(tree):
        blocked.append("missing entrypoint: convert(input_dir, output_dir, config)")

    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            validate_import(node, blocked)
        elif isinstance(node, ast.Call):
            validate_call(node, blocked, warnings)
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            if any(fragment in node.value for fragment in BLOCKED_PATH_FRAGMENTS):
                blocked.append(f"blocked system path literal: {node.value}")

    return {"passed": not blocked, "blocked_items": sorted(set(blocked)), "warnings": sorted(set(warnings))}


def has_convert_entrypoint(tree: ast.AST) -> bool:
    for node in tree.body if isinstance(tree, ast.Module) else []:
        if isinstance(node, ast.FunctionDef) and node.name == "convert":
            args = [arg.arg for arg in node.args.args]
            return args[:3] == ["input_dir", "output_dir", "config"]
    return False


def validate_import(node: ast.Import | ast.ImportFrom, blocked: list[str]) -> None:
    names: list[str] = []
    if isinstance(node, ast.Import):
        names = [alias.name for alias in node.names]
    else:
        names = [node.module or ""]
    for name in names:
        root = name.split(".")[0]
        if root in BLOCKED_IMPORTS:
            blocked.append(f"blocked import: {name}")
        elif root not in ALLOWED_IMPORTS:
            blocked.append(f"non-whitelisted import: {name}")


def validate_call(node: ast.Call, blocked: list[str], warnings: list[str]) -> None:
    if isinstance(node.func, ast.Name) and node.func.id in BLOCKED_CALLS:
        blocked.append(f"blocked call: {node.func.id}")
    if isinstance(node.func, ast.Attribute):
        attr = node.func.attr
        owner = ""
        if isinstance(node.func.value, ast.Name):
            owner = node.func.value.id
        if (owner, attr) in BLOCKED_ATTR_CALLS:
            blocked.append(f"blocked call: {owner}.{attr}")
        if attr == "open":
            warnings.append("open/pathlib open detected; runtime path must stay within task input/output")
