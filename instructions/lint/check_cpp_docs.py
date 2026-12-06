"""Check that C++ declarations have doc comments, by running Doxygen. Fail on any finding.

docs/COMMENTING.md asks for a file header, and a doc comment with every parameter documented
on each public declaration. Doxygen can check the second, but only inside a file that has a
`@file` comment, and only by writing output files. This script runs it so that neither gets
in the way:

    - it reports each C++ file with no `@file` comment, since Doxygen checks nothing in one;
    - it hands Doxygen the project's own C++ files, with a configuration that warns about
      undocumented declarations, parameters and return values, and writes Doxygen's output
      to a temporary folder that is deleted afterwards;
    - it prints Doxygen's warnings as findings.

Usage:
    python3 scripts/check_cpp_docs.py [DIRECTORY]      # default: the current directory

Files read: `.cpp`, `.cc`, `.cxx`, `.hpp`, `.hh`, `.hxx`, `.ipp` and `.h` files that git tracks
or would add, below DIRECTORY; outside a git repository, every such file outside dot-folders.
Left out: the files the dexiotites installer owns (the paths in the `files` table of
`.dexiotites.json`), as every check script the installer ships leaves them out; and files
matching a pattern in `.cpp-docs-ignore`, one pattern per line, for code the project did not
write. A pattern ending in `/` names a folder; any other is a shell pattern matched against
the whole relative path.

Prints one line per finding. A run with no findings prints how many files it read, or
`cpp docs: no files to check` when it read none, so a check that read nothing cannot be
taken for one that passed. Exit codes: 0 no findings; 1 findings; 2 the directory does not
exist, or Doxygen is not installed or failed to run. Requires Python 3.9 or newer and
Doxygen 1.9 or newer.

Installed by the dexiotites installer and replaced on update: do not edit this copy. To report
a fault in it, see docs/SOFTWARE-ENGINEERING.md section 12.
"""

from __future__ import annotations

import fnmatch
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SUFFIXES = (".cpp", ".cc", ".cxx", ".hpp", ".hh", ".hxx", ".ipp", ".h")
IGNORE_FILE = ".cpp-docs-ignore"
MANIFEST = ".dexiotites.json"
DOXYGEN_URL = "https://www.doxygen.nl/download.html"
# A Doxygen comment that documents the file itself.
_FILE_COMMAND = re.compile(r"(?:/\*[*!]|//[/!])[^\n]*?[@\\]file\b|^[ \t]*\*[ \t]*[@\\]file\b", re.MULTILINE)
# The configuration handed to Doxygen. `{inputs}` and `{out}` are filled in for each run.
# Private members are not required to have doc comments, as for the other languages' linters.
DOXYFILE = """\
INPUT                  = {inputs}
OUTPUT_DIRECTORY       = "{out}"
WARN_LOGFILE           = "{out}/warnings.log"
WARN_FORMAT            = "$file:$line: $text"
QUIET                  = YES
WARNINGS               = YES
WARN_IF_UNDOCUMENTED   = YES
WARN_IF_DOC_ERROR      = YES
WARN_IF_INCOMPLETE_DOC = YES
WARN_NO_PARAMDOC       = YES
WARN_AS_ERROR          = NO
EXTRACT_ALL            = NO
EXTRACT_PRIVATE        = NO
EXTRACT_STATIC         = NO
EXTENSION_MAPPING      = h=C++ ipp=C++
GENERATE_HTML          = NO
GENERATE_LATEX         = NO
GENERATE_XML           = YES
HAVE_DOT               = NO
"""


def ignore_patterns(root: Path) -> list[str]:
    """Reads the patterns of files this check leaves out.

    Args:
        root: The checked directory, which may hold a `.cpp-docs-ignore` file.

    Returns:
        The file's patterns, without comments and blank lines. Empty when there is no file.
    """
    try:
        lines = (root / IGNORE_FILE).read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    return [line.strip() for line in lines if line.strip() and not line.lstrip().startswith("#")]


def installed_files(root: Path) -> set[str]:
    """Lists the files the dexiotites installer owns in a project.

    Args:
        root: The checked directory, which may hold a `.dexiotites.json` manifest.

    Returns:
        The paths in the manifest's `files` table, relative to `root`. Empty when there is no
        manifest or it cannot be read.
    """
    try:
        manifest = json.loads((root / MANIFEST).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return set()
    files = manifest.get("files") if isinstance(manifest, dict) else None
    return set(files) if isinstance(files, dict) else set()


def cpp_files(root: Path) -> list[Path]:
    """Lists the C++ files to check below a directory, in a stable order.

    Args:
        root: The directory to search.

    Returns:
        Paths relative to `root`: the files with a suffix in `SUFFIXES` that git tracks or
        would add, or every such file outside dot-folders when `root` is not in a git
        repository. Files from `installed_files` and files matching a pattern from
        `ignore_patterns` are left out.
    """
    try:
        listed = subprocess.run(
            ["git", "-C", str(root), "ls-files", "--cached", "--others", "--exclude-standard"],
            capture_output=True, text=True, check=False)
        tracked = listed.returncode == 0
    except OSError:
        tracked = False
    if tracked:
        paths = [Path(line) for line in listed.stdout.splitlines() if line]
    else:
        paths = [p.relative_to(root) for p in root.rglob("*")
                 if not any(part.startswith(".") for part in p.relative_to(root).parts[:-1])]
    skip, owned = ignore_patterns(root), installed_files(root)

    def wanted(path: Path) -> bool:
        name = path.as_posix()
        if path.suffix not in SUFFIXES or name in owned or not (root / path).is_file():
            return False
        for pattern in skip:
            if pattern.endswith("/") and name.startswith(pattern):
                return False
            if fnmatch.fnmatchcase(name, pattern):
                return False
        return True

    return sorted(p for p in paths if wanted(p))


def missing_file_comments(root: Path, files: list[Path]) -> list[str]:
    """Reports each file that has no Doxygen comment for the file itself.

    Args:
        root: The checked directory.
        files: The files to look at, relative to `root`.

    Returns:
        One message per file without a `@file` or backslash-file command in a doc comment.
        Doxygen checks no declaration in such a file, so the finding stands for all of them.
    """
    out = []
    for rel in files:
        text = (root / rel).read_text(encoding="utf-8", errors="replace")
        if not _FILE_COMMAND.search(text):
            out.append(f"{rel.as_posix()}:1: no `@file` doc comment; Doxygen checks nothing in a file without one")
    return out


def doxygen_warnings(root: Path, files: list[Path], doxygen: str) -> list[str] | None:
    """Runs Doxygen on the files and returns its warnings.

    Args:
        root: The checked directory; Doxygen runs with it as its working directory.
        files: The files to hand to Doxygen, relative to `root`.
        doxygen: The Doxygen program to run.

    Returns:
        One message per warning, as `path:line: text` with the path relative to `root`, in
        Doxygen's order. None if Doxygen could not be run or ended with an error; its own
        message is then printed to standard error.

    Side effects:
        Doxygen writes its output to a temporary folder, which is removed before returning.
    """
    with tempfile.TemporaryDirectory(prefix="cpp-docs-") as out:
        config = DOXYFILE.format(inputs=" ".join(f'"{rel.as_posix()}"' for rel in files), out=out)
        try:
            run = subprocess.run([doxygen, "-"], input=config, cwd=root, capture_output=True, text=True, check=False)
        except OSError as exc:
            print(f"check_cpp_docs: cannot run {doxygen}: {exc}", file=sys.stderr)
            return None
        if run.returncode != 0:
            print(f"check_cpp_docs: doxygen failed:\n{run.stderr.strip()}", file=sys.stderr)
            return None
        log = Path(out) / "warnings.log"
        lines = log.read_text(encoding="utf-8", errors="replace").splitlines() if log.is_file() else []
    prefix = str(root.resolve()) + "/"
    warnings = []
    for line in lines:
        line = line.strip().removeprefix(prefix)
        if line and not line.startswith("warning: No output formats"):
            warnings.append(line)
    return warnings


def main(argv: list[str]) -> int:
    """Checks every C++ file below the directory named on the command line.

    Args:
        argv: The command-line arguments after the script name: at most one directory.

    Returns:
        The process exit status described in the file header.
    """
    root = Path(argv[0] if argv else ".")
    if not root.is_dir():
        print(f"check_cpp_docs: not a directory: {root}", file=sys.stderr)
        return 2
    files = cpp_files(root)
    if not files:
        print("cpp docs: no files to check")
        return 0
    count = f"{len(files)} file{'' if len(files) == 1 else 's'}"
    doxygen = shutil.which("doxygen")
    if doxygen is None:
        print(f"cpp docs: Doxygen is not installed or not on the PATH, so {count} could not be checked.\n"
              f"Install it from {DOXYGEN_URL} and run this check again.")
        return 2
    findings = missing_file_comments(root, files)
    warnings = doxygen_warnings(root, files, doxygen)
    if warnings is None:
        return 2
    findings += warnings
    if findings:
        print("\n".join(findings))
        print(f"\n{len(findings)} finding(s). Write the missing documentation; see docs/COMMENTING.md "
              "section 6. Never silence a finding with placeholder text.")
        return 1
    print(f"cpp docs: no findings ({count})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
