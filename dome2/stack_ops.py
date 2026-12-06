#!/usr/bin/env python3
# stack_ops — operations across every DOME package in the stack registry
# Author: Pito Salas and Claude Code
# Version: 4
# Created: 2026-11-16
# Updated: 2026-12-06
# Open Source Under MIT license
"""Command-line tool for operations that span the DOME stack.

Run from the dome2 checkout, normally through the Makefile:

    python3 -m dome2.stack_ops clone --registry stack/packages.yaml --src ..
    python3 -m dome2.stack_ops pull --registry stack/packages.yaml --src ..
    python3 -m dome2.stack_ops status --registry stack/packages.yaml --src ..

All act on every registered package, whatever its `runs_on`, as a peer of
dome2 under `--src` (the workspace `src/` directory).

- `clone` runs `git clone <repo> <src>/<name>` for each package whose path
  doesn't exist yet. An existing path is left alone, whatever is in it.
- `pull` runs `git pull --ff-only` in each package. A missing package is a
  failure that points to `clone`; `pull` never clones by itself. Each line
  starts `CLEAN` (already up to date), `PULLED` (new commits) or `FAIL`.
- `status` runs `git fetch`, then prints `CLEAN  <name>` or `DIRTY  <name>`
  per repo. DIRTY means uncommitted files, commits to push or commits to
  pull. A repo with no upstream branch, a failed fetch or a missing checkout
  prints `FAIL   <name>: <why>`.

`--extra <dir>` adds a git repo that is not a DOME package (`~/rosutils`,
the shared shell setup) to `pull` and `status`; `clone` ignores it. An extra
that is not on this computer prints `SKIP` and is not a failure.

One failure does not stop the others. The summary lists every failure and
the exit status is 1 if there was any.
"""

import argparse
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from dome2.stack_registry import StackPackage, load_registry


@dataclass(frozen=True)
class PackageResult:
    name: str
    is_ok: bool
    detail: str


def run_git(name: str, git_args: list[str]) -> PackageResult:
    completed = subprocess.run(
        ["git", *git_args], capture_output=True, text=True, check=False
    )
    is_ok = completed.returncode == 0
    lines = (completed.stdout + completed.stderr).strip().splitlines()
    # On success git's first line says what happened ("Updating a..b",
    # "Already up to date.", "Cloning into ..."); on failure the error is last.
    detail = (lines[0] if is_ok else lines[-1]) if lines else ""
    return PackageResult(name, is_ok, detail)


def git(package_dir: Path, *git_args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(package_dir), *git_args],
        capture_output=True,
        text=True,
        check=False,
    )


def missing_result(package: StackPackage) -> PackageResult:
    return PackageResult(package.name, False, "not checked out; run: make clone")


def uncommitted_count(package_dir: Path) -> int:
    return len(git(package_dir, "status", "--porcelain").stdout.splitlines())


def behind_ahead(package_dir: Path) -> tuple[int, int] | None:
    """Commits to pull and to push against the upstream; None if there is none."""
    completed = git(package_dir, "rev-list", "--left-right", "--count", "@{u}...HEAD")
    if completed.returncode != 0:
        return None
    behind, ahead = completed.stdout.split()
    return int(behind), int(ahead)


def pull_package(package: StackPackage, src_dir: Path) -> PackageResult:
    package_dir = src_dir / package.name
    if not package_dir.is_dir():
        return missing_result(package)
    return run_git(package.name, ["-C", str(package_dir), "pull", "--ff-only"])


def clone_package(package: StackPackage, src_dir: Path) -> PackageResult:
    package_dir = src_dir / package.name
    if package_dir.exists():
        return PackageResult(package.name, True, "already present")
    return run_git(package.name, ["clone", package.repo, str(package_dir)])


CLEAN_DETAIL = "clean"


def status_package(package: StackPackage, src_dir: Path) -> PackageResult:
    package_dir = src_dir / package.name
    if not package_dir.is_dir():
        return missing_result(package)
    fetched = run_git(package.name, ["-C", str(package_dir), "fetch", "--quiet"])
    if not fetched.is_ok:
        return PackageResult(package.name, False, f"fetch failed: {fetched.detail}")
    counts = behind_ahead(package_dir)
    if counts is None:
        return PackageResult(package.name, False, "no upstream branch")
    behind, ahead = counts
    parts = [
        f"{count} {label}"
        for count, label in (
            (uncommitted_count(package_dir), "uncommitted"),
            (ahead, "to push"),
            (behind, "to pull"),
        )
        if count
    ]
    return PackageResult(package.name, True, ", ".join(parts) or CLEAN_DETAIL)


OPERATIONS: dict[str, Callable[[StackPackage, Path], PackageResult]] = {
    "clone": clone_package,
    "pull": pull_package,
    "status": status_package,
}


UP_TO_DATE_DETAIL = "Already up to date."


def result_label(result: PackageResult, operation: str) -> str:
    """FAIL on failure; for pull, CLEAN if nothing came down, else PULLED."""
    if not result.is_ok:
        return "FAIL"
    if operation != "pull":
        return "ok"
    return "CLEAN" if result.detail.startswith(UP_TO_DATE_DETAIL) else "PULLED"


def summary_lines(results: list[PackageResult], operation: str) -> list[str]:
    """One line per package, then a total line naming any failures."""
    lines = [
        f"{result_label(result, operation):<6} {result.name}: {result.detail}"
        for result in results
    ]
    failed = [result.name for result in results if not result.is_ok]
    if failed:
        lines.append(
            f"{operation}: {len(failed)} of {len(results)} failed: {', '.join(failed)}"
        )
    else:
        lines.append(f"{operation}: all {len(results)} packages ok")
    return lines


def status_lines(results: list[PackageResult]) -> list[str]:
    """`CLEAN  name` or `DIRTY  name` per repo; a failure is `FAIL   name: why`."""
    lines = []
    for result in results:
        if not result.is_ok:
            lines.append(f"FAIL   {result.name}: {result.detail}")
        else:
            label = "CLEAN" if result.detail == CLEAN_DETAIL else "DIRTY"
            lines.append(f"{label}  {result.name}")
    return lines


def run_operation(
    operation: str, registry_path: Path, src_dir: Path, extra_dirs: list[Path]
) -> int:
    package_op = OPERATIONS[operation]
    packages = load_registry(registry_path)
    if operation != "status":
        print(f"{operation}: {len(packages)} packages in {src_dir}")
    results = [package_op(package, src_dir) for package in packages]
    for extra_dir in extra_dirs if operation != "clone" else []:
        if extra_dir.is_dir():
            extra = StackPackage(extra_dir.name, "", "both")
            results.append(package_op(extra, extra_dir.parent))
        else:
            print(f"SKIP   {extra_dir.name}: not at {extra_dir}")
    if operation == "status":
        print("\n".join(status_lines(results)))
    else:
        print("\n".join(summary_lines(results, operation)))
    return 0 if all(result.is_ok for result in results) else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="stack_ops", description=__doc__)
    parser.add_argument("operation", choices=list(OPERATIONS))
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--src", type=Path, required=True, help="workspace src/ dir")
    parser.add_argument(
        "--extra",
        type=Path,
        action="append",
        default=[],
        help="another git repo to pull and report on; may be repeated",
    )
    args = parser.parse_args(argv)
    return run_operation(args.operation, args.registry, args.src.resolve(), args.extra)


if __name__ == "__main__":
    sys.exit(main())
