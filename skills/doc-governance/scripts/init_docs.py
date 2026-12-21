#!/usr/bin/env python3
"""Initialize requirement docs from the shared governance templates."""

import argparse
from datetime import date
from pathlib import Path
import subprocess
import sys


TEMPLATES = Path(__file__).resolve().parents[3] / "governance/docs/templates"


def validate_branch(branch):
    if not branch or branch.startswith("-"):
        raise ValueError("Branch name must be a non-empty branch name.")
    result = subprocess.run(
        ["git", "check-ref-format", "--branch", branch],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        raise ValueError("Branch name is not a valid Git branch name.")


def init_docs(project_root, branch, include_parallel_plan=False):
    if not TEMPLATES.is_dir():
        raise ValueError("Documentation templates are missing from the skill repository.")
    project_root = Path(project_root).resolve()
    if not project_root.is_dir():
        raise ValueError("Project root does not exist.")
    validate_branch(branch)
    docs = project_root / "docs" / branch
    if any(path.is_symlink() for path in (docs, *docs.parents)):
        raise ValueError("Documentation path must not use symlinks.")
    docs.mkdir(parents=True, exist_ok=True)

    created = []
    kept = []
    for template in sorted(TEMPLATES.rglob("*")):
        if template.is_symlink():
            raise ValueError("Documentation templates must not be symlinks.")
        if template.name.startswith("."):
            continue
        if template.name == "module-breakdown.md" and not include_parallel_plan:
            continue
        path = docs / template.relative_to(TEMPLATES)
        if any(parent.is_symlink() for parent in (path, *path.parents)):
            raise ValueError("Documentation entries must not be symlinks.")
        if template.is_dir():
            path.mkdir(exist_ok=True)
        elif path.exists():
            kept.append(path)
        else:
            body = template.read_text(encoding="utf-8").replace("{{date}}", date.today().isoformat())
            with path.open("x", encoding="utf-8") as output:
                output.write(body)
            created.append(path)
    return docs, created, kept


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project_root", type=Path, help="Target repository or project root")
    parser.add_argument("branch", help="Branch name; docs are created under docs/<branch>/")
    parser.add_argument(
        "--parallel",
        action="store_true",
        help="Also create module-breakdown.md after the user confirms parallel development",
    )
    args = parser.parse_args()
    try:
        docs, created, kept = init_docs(args.project_root, args.branch, args.parallel)
    except (OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    print(f"docs: {docs}")
    for path in created:
        print(f"created: {path.relative_to(docs)}")
    for path in kept:
        print(f"kept: {path.relative_to(docs)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
