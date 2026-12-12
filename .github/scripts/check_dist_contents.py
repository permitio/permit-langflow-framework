"""Check that the built wheel and sdist ship permit_langflow and no other package.

Usage: python check_dist_contents.py DIST_DIR

DIST_DIR must hold exactly one wheel and one sdist, as `uv build` writes them. The wheel may hold
only `permit_langflow/` and its `.dist-info` directory. The sdist may hold nothing outside its
`permit_langflow-X.Y.Z/` directory, no directory in it but `src/`, and nothing in `src/` but
`permit_langflow/`. Both must contain `permit_langflow/__init__.py`.
"""

import sys
import tarfile
import zipfile
from pathlib import Path, PurePosixPath

PACKAGE = "permit_langflow"


def _one(dist: Path, pattern: str) -> Path:
    found = sorted(dist.glob(pattern))
    if len(found) != 1:
        names = [path.name for path in found]
        sys.exit(f"Expected one {pattern} in {dist}, found {len(found)}: {names}")
    return found[0]


def check_wheel(wheel: Path) -> list[str]:
    """Return the problems with the wheel's contents, or an empty list."""
    with zipfile.ZipFile(wheel) as archive:
        names = archive.namelist()
    problems = []
    for name in names:
        top = PurePosixPath(name).parts[0]
        if top != PACKAGE and not (top.startswith(f"{PACKAGE}-") and top.endswith(".dist-info")):
            problems.append(f"{wheel.name}: {name} is outside {PACKAGE}/ and its .dist-info")
    if f"{PACKAGE}/__init__.py" not in names:
        problems.append(f"{wheel.name}: no {PACKAGE}/__init__.py")
    return problems


def check_sdist(sdist: Path) -> list[str]:
    """Return the problems with the sdist's contents, or an empty list."""
    root = sdist.name.removesuffix(".tar.gz")
    with tarfile.open(sdist) as archive:
        members = archive.getmembers()
    problems = []
    names = set()
    for member in members:
        parts = PurePosixPath(member.name).parts
        if parts[0] != root:
            problems.append(f"{sdist.name}: {member.name} is outside {root}/")
            continue
        names.add(member.name)
        inside = parts[1:]
        if len(inside) == 1 and member.isdir() and inside[0] != "src":
            problems.append(f"{sdist.name}: {member.name} is a directory other than src/")
        if inside[:1] == ("src",) and inside[1:2] not in {(), (PACKAGE,)}:
            problems.append(f"{sdist.name}: {member.name} is in src/ but not in {PACKAGE}/")
    if f"{root}/src/{PACKAGE}/__init__.py" not in names:
        problems.append(f"{sdist.name}: no src/{PACKAGE}/__init__.py")
    return problems


def main() -> None:
    """Check the distributions in the directory named on the command line."""
    match sys.argv[1:]:
        case [dist_dir]:
            dist = Path(dist_dir)
        case _:
            sys.exit(__doc__)
    problems = check_wheel(_one(dist, "*.whl")) + check_sdist(_one(dist, "*.tar.gz"))
    for problem in problems:
        print(f"::error title=Unexpected distribution contents::{problem}")
    if problems:
        sys.exit(1)
    print(f"The wheel and the sdist in {dist} ship {PACKAGE} and nothing else.")


if __name__ == "__main__":
    main()
