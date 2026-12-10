#!/usr/bin/env python3
# test_launch_conventions — static checks of stack/launch_conventions.md
# Author: Pito Salas and Claude Code
# Version: 15
# Created: 2026-11-17
# Updated: 2026-12-10
# Open Source Under MIT license
"""Check every DOME launch file against stack/launch_conventions.md.

Static only: files are parsed with `ast` and regexes, never launched. Every
registered package checked out next to dome2 is covered; a missing checkout is
reported as a skip.

Per launch file, one test collects every violation of: the allowed file names,
the header, the `@launch_this` entry function (name, docstring, literal
defaults, plain types, documented arguments), better_launch only, and the
two-level rule. Files the conventions list as known exceptions are skipped.

Files not yet converted are listed in NOT_YET_CONVERTED and run as strict
xfails: each F05 step removes the entries it fixes, and an entry that starts
passing fails until it is removed, so the list can only shrink.

Repo-wide tests check stale launch-file references in launch files, READMEs
and stack/ docs, and that the inventory matches the files.

For dome2's own files: each is in the conventions doc's table and in
README.md's; every include names a launch file that exists; an include's
fixed arguments are declared by their target with a fitting type; a forwarded
argument has the same type in the target; and only `base.launch.py` includes
what base starts (drivers, battery, pad driving).
"""

import ast
import fnmatch
import re
from pathlib import Path

import pytest

from dome2.stack_registry import load_registry

REPO_DIR = Path(__file__).parent.parent
SRC_DIR = REPO_DIR.parent
STACK_DIR = REPO_DIR / "stack"
NON_PACKAGE_DIRS = {"build", "install", "log"}
REGISTERED = [p.name for p in load_registry(STACK_DIR / "packages.yaml")]
CHECKED_OUT = [name for name in REGISTERED if (SRC_DIR / name).is_dir()]

ALLOWED_NAMES = {"robot.launch.py", "remote.launch.py"}
TABLE_ROW_RE = re.compile(r"^\| `(\w+\.launch\.py)` \|", re.MULTILINE)


def table_files(doc: Path, heading: str) -> set[str]:
    """Launch files named in the first column of the tables under a heading."""
    section = doc.read_text().split(f"\n{heading}\n", 1)[1]
    return set(TABLE_ROW_RE.findall(re.split(r"\n## ", section, maxsplit=1)[0]))


DOME2_ALLOWED_NAMES = table_files(
    STACK_DIR / "launch_conventions.md", "## dome2's launch files"
) | {"drivers.launch.py"}
PLAIN_TYPES = {"str", "bool", "int", "float"}
FORBIDDEN_MODULES = {"launch", "launch_ros"}
PRESENT_VERDICTS = {"keep", "blocked", "f06"}
SELF_REFERENCING_DOCS = {"launch_inventory.md", "launch_conventions.md"}

# (repo, file glob), mirrored in launch_conventions.md's "Known exceptions".
KNOWN_EXCEPTIONS = [
    ("dome_nav", "robot_nav.launch.py"),
    ("dome_nav", "robot_explore.launch.py"),
    ("dome_mission", "mission_explore.launch.py"),
]

# repo/file or doc path; F05 steps remove entries as they fix them.
NOT_YET_CONVERTED: set[str] = set()

LAUNCH_NAME_RE = re.compile(r"\b(\w+\.launch\.py)\b")
PACKAGE_REF_RE = re.compile(r"(?:\bbl|ros2 launch)\s+(\w+)\s+(\w+\.launch\.py)")
PACKAGE_XML_NAME_RE = re.compile(r"<name>\s*([\w-]+)\s*</name>")


def package_dirs(root: Path) -> dict[str, Path]:
    """Map each ROS package name under root (depth 0-2) to its directory."""
    found = {}
    for pattern in ("package.xml", "*/package.xml", "*/*/package.xml"):
        for xml_path in root.glob(pattern):
            if NON_PACKAGE_DIRS & set(xml_path.relative_to(root).parts):
                continue
            match = PACKAGE_XML_NAME_RE.search(xml_path.read_text())
            if match:
                found[match.group(1)] = xml_path.parent
    return found


ALL_PACKAGES = package_dirs(SRC_DIR)
REPO_PACKAGES = {name: set(package_dirs(SRC_DIR / name)) for name in CHECKED_OUT}
DOME_PACKAGES = set().union(*REPO_PACKAGES.values())


def repo_launch_files(repo: str) -> list[Path]:
    return sorted(
        path
        for path in (SRC_DIR / repo).glob("**/launch/*.launch.py")
        if not NON_PACKAGE_DIRS & set(path.parts)
    )


ALL_LAUNCH_FILES = [
    (repo, path) for repo in CHECKED_OUT for path in repo_launch_files(repo)
]


def is_known_exception(repo: str, file_name: str) -> bool:
    return any(
        repo == ex_repo and fnmatch.fnmatch(file_name, ex_glob)
        for ex_repo, ex_glob in KNOWN_EXCEPTIONS
    )


def pending(key: str, *values) -> pytest.param:
    marks = []
    if key in NOT_YET_CONVERTED:
        marks = pytest.mark.xfail(strict=True, reason="not yet converted (F05)")
    return pytest.param(*values, id=key, marks=marks)


def header_violations(path: Path, source: str) -> list[str]:
    header = []
    for line in source.splitlines()[1:]:
        if not line.startswith("#"):
            break
        header.append(line)
    problems = []
    if not header or not header[0].startswith(f"# {path.name} — "):
        problems.append("header must start with '# <file name> — <description>'")
    if not any(line.startswith("# Author:") for line in header):
        problems.append("header has no Author line")
    if "# Open Source Under MIT license" not in header:
        problems.append("header has no license line")
    if not any("bl " in line for line in header):
        problems.append("header has no 'bl ...' usage example")
    return problems


def is_launch_this(decorator: ast.expr) -> bool:
    target = decorator.func if isinstance(decorator, ast.Call) else decorator
    return isinstance(target, ast.Name) and target.id == "launch_this"


def is_literal(node: ast.expr) -> bool:
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        node = node.operand
    return isinstance(node, ast.Constant)


def is_plain_type(annotation: ast.expr | None) -> bool:
    if isinstance(annotation, ast.Name):
        return annotation.id in PLAIN_TYPES
    return (
        isinstance(annotation, ast.Subscript)
        and isinstance(annotation.value, ast.Name)
        and annotation.value.id == "Literal"
    )


def entry_violations(path: Path, tree: ast.Module) -> list[str]:
    entries = [
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef)
        and any(map(is_launch_this, node.decorator_list))
    ]
    if len(entries) != 1:
        return [f"needs exactly one @launch_this function, found {len(entries)}"]
    entry = entries[0]
    problems = []
    expected_name = path.name.removesuffix(".launch.py") + "_launch"
    if entry.name != expected_name:
        problems.append(f"entry function is {entry.name}, expected {expected_name}")
    docstring = ast.get_docstring(entry) or ""
    if not docstring:
        problems.append("entry function has no docstring")
    args = entry.args.args
    defaults = [None] * (len(args) - len(entry.args.defaults)) + entry.args.defaults
    for arg, default in zip(args, defaults, strict=True):
        if default is None or not is_literal(default):
            problems.append(f"argument {arg.arg} needs a literal default")
        if not is_plain_type(arg.annotation):
            problems.append(f"argument {arg.arg} needs a plain type annotation")
        if arg.arg not in docstring:
            problems.append(f"argument {arg.arg} is not documented")
    return problems


def import_violations(tree: ast.Module) -> list[str]:
    problems = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            modules = [node.module or ""]
        else:
            modules = []
        for module in modules:
            if module.split(".")[0] in FORBIDDEN_MODULES:
                problems.append(f"imports {module}")
        if isinstance(node, ast.Name) and node.id == "LaunchDescription":
            problems.append("builds a LaunchDescription")
    return problems


def called_package(call: ast.Call) -> str | None:
    """Package named by a bl.node / bl.include call, if given as a literal."""
    if not (
        isinstance(call.func, ast.Attribute) and call.func.attr in {"node", "include"}
    ):
        return None
    candidates = call.args[:1] + [
        kw.value for kw in call.keywords if kw.arg == "package"
    ]
    for value in candidates:
        if isinstance(value, ast.Constant) and isinstance(value.value, str):
            return value.value
    return None


def two_level_violations(repo: str, tree: ast.Module) -> list[str]:
    if repo == "dome2":
        return []
    foreign = DOME_PACKAGES - REPO_PACKAGES[repo]
    return [
        f"starts or includes DOME package {package}"
        for node in ast.walk(tree)
        if isinstance(node, ast.Call) and (package := called_package(node)) in foreign
    ]


def launch_file_violations(repo: str, path: Path) -> list[str]:
    source = path.read_text()
    tree = ast.parse(source)
    allowed = DOME2_ALLOWED_NAMES if repo == "dome2" else ALLOWED_NAMES
    problems = [] if path.name in allowed else [f"file name {path.name} not allowed"]
    if not ast.get_docstring(tree):
        problems.append("no module docstring")
    problems += header_violations(path, source)
    problems += entry_violations(path, tree)
    problems += import_violations(tree)
    problems += two_level_violations(repo, tree)
    return problems


@pytest.mark.parametrize("package", REGISTERED)
def test_registered_package_checked_out(package):
    if package not in CHECKED_OUT:
        pytest.skip(
            f"{package} is not checked out next to dome2; its checks are skipped"
        )


@pytest.mark.parametrize(
    "repo, path",
    [pending(f"{repo}/{path.name}", repo, path) for repo, path in ALL_LAUNCH_FILES],
)
def test_launch_file_follows_convention(repo, path):
    if is_known_exception(repo, path.name):
        pytest.skip("known exception in launch_conventions.md")
    assert launch_file_violations(repo, path) == []


def test_known_exceptions_are_listed_in_conventions_doc():
    conventions = (STACK_DIR / "launch_conventions.md").read_text()
    for _, file_glob in KNOWN_EXCEPTIONS:
        assert f"`{file_glob}`" in conventions, file_glob


def referencing_docs() -> list[Path]:
    """Launch files, READMEs and stack/ docs that name launch files to run.

    The inventory and the conventions doc are left out: they name deleted and
    planned files on purpose.
    """
    docs = [
        path
        for repo, path in ALL_LAUNCH_FILES
        if not is_known_exception(repo, path.name)
    ]
    docs += [SRC_DIR / repo / "README.md" for repo in CHECKED_OUT]
    docs += [p for p in STACK_DIR.glob("*.md") if p.name not in SELF_REFERENCING_DOCS]
    return [doc for doc in docs if doc.is_file()]


def package_has_launch_file(package: str, file_name: str) -> bool:
    package_dir = ALL_PACKAGES.get(package)
    if package_dir is None:
        installed = list(Path("/opt/ros").glob(f"*/share/{package}"))
        if not installed:
            pytest.skip(f"package {package} not found in src or /opt/ros")
        package_dir = installed[0]
    return any(package_dir.glob(f"**/launch/{file_name}"))


EXISTING_NAMES = {
    path.name
    for path in SRC_DIR.glob("*/**/launch/*.launch.py")
    if not NON_PACKAGE_DIRS & set(path.relative_to(SRC_DIR).parts)
}


def stale_references(doc: Path) -> list[str]:
    text = doc.read_text()
    stale = [
        name for name in set(LAUNCH_NAME_RE.findall(text)) if name not in EXISTING_NAMES
    ]
    for package, file_name in PACKAGE_REF_RE.findall(text):
        if package in DOME_PACKAGES and not package_has_launch_file(package, file_name):
            stale.append(f"{package} {file_name}")
    return sorted(stale)


@pytest.mark.parametrize(
    "doc",
    [pending(str(doc.relative_to(SRC_DIR)), doc) for doc in referencing_docs()],
)
def test_no_stale_launch_file_references(doc):
    assert stale_references(doc) == []


def inventory_present_files() -> dict[str, set[str]]:
    """Per repo, the inventory's files whose verdict says they exist."""
    present: dict[str, set[str]] = {}
    repo = None
    for line in (STACK_DIR / "launch_inventory.md").read_text().splitlines():
        if heading := re.match(r"## (\w+) \(\d+ files?", line):
            repo = heading.group(1)
            present[repo] = set()
        elif repo and (
            row := re.match(r"\| `([\w.]+\.launch\.py)` \|.*\| \*\*(\w+)", line)
        ):
            verdict = row.group(2).lower()
            if verdict in PRESENT_VERDICTS:
                present[repo].add(row.group(1))
            elif verdict == "rename":
                new_name = re.search(r"\*\*rename\*\* to `([\w.]+)`", line)
                present[repo].add(new_name.group(1))
    return present


@pytest.mark.parametrize("key", [pending("inventory", "inventory")])
def test_inventory_matches_launch_files(key):
    present = inventory_present_files()
    for repo in CHECKED_OUT:
        actual = {path.name for path in repo_launch_files(repo)}
        assert present.get(repo, set()) == actual, repo


DOME2_LAUNCH_FILES = repo_launch_files("dome2")
BASE_ONLY_INCLUDES = {
    ("dome2", "drivers.launch.py"),
    ("linorobot2_bringup", "bringup.launch.py"),
    ("dome_telemetry", "robot.launch.py"),
    ("dome_pad", "robot.launch.py"),
}


def literal_includes(path: Path) -> list[tuple[str, str, dict[str, object]]]:
    """Each `bl.include(package, file, ...)` call, with its literal arguments."""
    found = []
    for node in ast.walk(ast.parse(path.read_text())):
        if not (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "include"
        ):
            continue
        package, file_name = (ast.literal_eval(arg) for arg in node.args[:2])
        fixed_args = {
            kw.arg: kw.value.value
            for kw in node.keywords
            if isinstance(kw.value, ast.Constant)
        }
        found.append((package, file_name, fixed_args))
    return found


DOME2_INCLUDES = [
    pytest.param(path, *include, id=f"{path.name}->{include[0]}/{include[1]}")
    for path in DOME2_LAUNCH_FILES
    for include in literal_includes(path)
]


def entry_annotations(path: Path) -> dict[str, str] | None:
    """Argument name -> annotation, for a file's @launch_this function.

    None if the file has no such function: it is a stock ROS launch file.
    """
    for node in ast.parse(path.read_text()).body:
        if isinstance(node, ast.FunctionDef) and any(
            map(is_launch_this, node.decorator_list)
        ):
            return {arg.arg: ast.unparse(arg.annotation) for arg in node.args.args}
    return None


def target_annotations(package: str, file_name: str) -> dict[str, str] | None:
    """The target's declared arguments; None if it isn't a better_launch file."""
    package_dir = ALL_PACKAGES.get(package)
    if package_dir is None or not file_name.endswith(".py"):
        return None
    return entry_annotations(next(package_dir.glob(f"**/launch/{file_name}")))


def test_readme_table_lists_dome2_launch_files():
    listed = table_files(REPO_DIR / "README.md", "## How it works")
    assert listed == {path.name for path in DOME2_LAUNCH_FILES}


@pytest.mark.parametrize("path, package, file_name, fixed_args", DOME2_INCLUDES)
def test_dome2_include_target_exists(path, package, file_name, fixed_args):
    assert package_has_launch_file(package, file_name)


@pytest.mark.parametrize("path, package, file_name, fixed_args", DOME2_INCLUDES)
def test_dome2_include_args_fit_their_target(path, package, file_name, fixed_args):
    declared = target_annotations(package, file_name)
    if declared is None:
        pytest.skip(f"{package}/{file_name} is not a better_launch file in src")
    fixed_args = dict(fixed_args)
    # An option of include itself, not an argument of the target. False
    # turns off better_launch's pass-through by name.
    is_forwarding = fixed_args.pop("pass_launch_func_args", True)
    for name, value in fixed_args.items():
        assert declared.get(name) == type(value).__name__, name
    if not is_forwarding:
        return
    forwarded = entry_annotations(path)
    for name in forwarded.keys() & declared.keys():
        assert forwarded[name] == declared[name], name


@pytest.mark.parametrize(
    "path",
    [
        path
        for path in DOME2_LAUNCH_FILES
        if path.name not in {"base.launch.py", "drivers.launch.py"}
    ],
    ids=lambda path: path.name,
)
def test_only_base_includes_what_base_starts(path):
    included = {(package, name) for package, name, _ in literal_includes(path)}
    assert not included & BASE_ONLY_INCLUDES
