"""Checks that every named Lua function in a project has a doc comment.

The Lua finish gate in `docs/COMMENTING.md` section 8 runs this script after
lua-language-server, because the language server checks only two kinds of function: globals,
and local functions assigned to a field of the module table. It passes these without a word:

    local function step() end          a local, used in the file or returned in a table
    return { step = step }
    function M.step() end              a function declared as a field
    M.step = function() end

A script that returns a table of local functions is therefore not checked at all. This script
covers the gap with the mechanical part of the guide's section 6:

    - the file starts with a `--` header comment;
    - a `---` block sits directly above each named function;
    - the block has a description line, not annotations alone;
    - the block has one `---@param` line per parameter.

It does not check `---@return` lines. The language server does, for any function that has at
least one annotation, and it knows which functions return a value.

Which files are checked: every `.lua` file below the directory, leaving out dot-folders, files
git ignores, and the folders named in `workspace.ignoreDir` of the project's `.luarc.json`.
Both checks therefore skip the same folders, and that setting is the one place to list them.

Functions named `test_*` are left out, as the guide's section 2.3 allows.

Usage:
    python3 scripts/check_lua_docs.py [DIR]        (default: the current directory)

Prints one line per finding. A run with no findings prints how many files it read, or
`lua docs: no files to check` when it read none, so a check that read nothing cannot be taken
for one that passed. Exit codes: 0 no findings; 1 findings; 2 the directory does not
exist. Requires Python 3.9 or newer; git is used when the directory is in a repository.

Installed by the dexiotites installer and replaced on update: do not edit this copy. To report
a fault in it, see docs/SOFTWARE-ENGINEERING.md section 12.
"""

from __future__ import annotations

import fnmatch
import json
import re
import subprocess
import sys
from pathlib import Path

# `function name(`, `local function name(`, `function M.name(` and `function M:name(`.
_DECLARED = re.compile(
    r"^[ \t]*(?:local[ \t]+)?function[ \t]+([A-Za-z_][\w.]*(?::[A-Za-z_]\w*)?)[ \t]*\(", re.MULTILINE)
# `name = function(`, `local name = function(` and `M.name = function(`. A field in a table
# constructor has the same shape and is checked too.
_ASSIGNED = re.compile(
    r"^[ \t]*(?:local[ \t]+)?([A-Za-z_][\w.]*)[ \t]*=[ \t]*function[ \t]*\(", re.MULTILINE)
# The opening of a long string or long comment: `[[`, `[=[`, `[==[` and so on.
MANIFEST = ".dexiotites.json"
_LONG_OPEN = re.compile(r"\[(=*)\[")
# Parameters that need no `---@param` line: the implicit receiver, a placeholder, varargs.
_UNDOCUMENTED_PARAMS = {"self", "_", "..."}


def split_code_and_docs(text: str) -> tuple[str, dict[int, str]]:
    """Separates the code of a Lua file from its doc comment lines.

    Args:
        text: The whole file.

    Returns:
        Two values. The first is the text with every comment and every string's contents
        replaced by spaces, so that a search of it finds code only; line breaks are kept, so
        positions and line numbers still match the file. The second maps the number of each
        line that holds only a `---` comment, counted from one, to that comment's text.
    """
    out = list(text)
    docs: dict[int, str] = {}
    size = len(text)

    def blank(start: int, end: int) -> None:
        for k in range(start, end):
            if out[k] != "\n":
                out[k] = " "

    def long_end(start: int, level: str) -> int:
        close = text.find("]" + level + "]", start)
        return size if close < 0 else close + len(level) + 2

    i = 0
    while i < size:
        ch = text[i]
        if text.startswith("--", i):
            opening = _LONG_OPEN.match(text, i + 2)
            if opening:
                end = long_end(opening.end(), opening.group(1))
            else:
                end = text.find("\n", i)
                end = size if end < 0 else end
                line_start = text.rfind("\n", 0, i) + 1
                if text.startswith("---", i) and not text[line_start:i].strip():
                    docs[text.count("\n", 0, i) + 1] = text[i:end].strip()
            blank(i, end)
            i = end
        elif ch in "\"'":
            end = i + 1
            while end < size and text[end] not in (ch, "\n"):
                end += 2 if text[end] == "\\" else 1
            end = min(end + 1, size)
            blank(i + 1, end - 1)
            i = end
        elif ch == "[" and (opening := _LONG_OPEN.match(text, i)):
            end = long_end(opening.end(), opening.group(1))
            blank(i, end)
            i = end
        else:
            i += 1
    return "".join(out), docs


def check_text(text: str, label: str) -> list[str]:
    """Lists the documentation findings of one Lua file's text.

    Args:
        text: The whole file.
        label: The file's path as it should appear in the messages.

    Returns:
        One message per finding, in file order, each starting with `label` and the line number
        counted from one. Empty when the file is clean, and for a file with no content.
    """
    if not text.strip():
        return []
    code, docs = split_code_and_docs(text)
    lines = text.splitlines()
    found: list[tuple[int, str]] = []

    # The header is the first line, or the second when the first is a `#!` line. A type
    # description file must start with `---@meta`, so the header rule cannot apply to it.
    first = 2 if lines[0].startswith("#") and len(lines) > 1 else 1
    head = lines[first - 1]
    if not head.startswith("---@meta") and (not head.startswith("--") or head.startswith("---")):
        found.append((first, "the file must start with a `--` header comment"))

    for match in sorted([*_DECLARED.finditer(code), *_ASSIGNED.finditer(code)], key=lambda m: m.start()):
        name = match.group(1)
        if re.split(r"[.:]", name)[-1].startswith("test_"):
            continue
        number = code.count("\n", 0, match.start()) + 1
        block: list[str] = []
        above = number - 1
        while above in docs:
            block.append(docs[above])
            above -= 1
        if not block:
            found.append((number, f"function `{name}` has no `---` doc comment directly above it"))
            continue
        if all(entry.startswith("---@") for entry in block):
            found.append((number, f"function `{name}` has annotations but no description line"))
        documented = {entry.split()[1].rstrip("?") for entry in block
                      if entry.startswith("---@param") and len(entry.split()) > 1}
        close = code.find(")", match.end())
        params = code[match.end():close if close >= 0 else match.end()]
        for param in (p.strip() for p in params.split(",")):
            if param and param not in _UNDOCUMENTED_PARAMS and param not in documented:
                found.append((number, f"function `{name}` has no `---@param {param}` line"))
    return [f"{label}:{number}: {message}" for number, message in found]


def ignored_dirs(root: Path) -> list[str]:
    """Reads the folders the language server is told to skip.

    Args:
        root: The project directory, which may hold a `.luarc.json`.

    Returns:
        The entries of `workspace.ignoreDir`, without surrounding slashes. Empty when the file
        is missing, is not valid JSON, or does not have the setting.
    """
    try:
        config = json.loads((root / ".luarc.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    if not isinstance(config, dict):
        return []
    # The setting may be written flat, flat with the editor's `Lua.` prefix, or nested.
    nested = config.get("workspace")
    value = (config.get("workspace.ignoreDir") or config.get("Lua.workspace.ignoreDir")
             or (nested.get("ignoreDir") if isinstance(nested, dict) else None) or [])
    if not isinstance(value, list):
        return []
    return [entry.strip("/").removeprefix("./") for entry in value if isinstance(entry, str)]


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


def lua_files(root: Path) -> list[Path]:
    """Lists the Lua files to check below a directory, in a stable order.

    Args:
        root: The directory to search.

    Returns:
        Paths relative to `root`. Left out: files inside a dot-folder, files git ignores when
        `root` is in a git repository, files from `installed_files`, and files under a folder
        that `ignored_dirs` names. An
        entry of that list with no slash matches a folder of that name at any depth and may
        use `*`; an entry with a slash matches that path from `root`.
    """
    try:
        listed = subprocess.run(
            ["git", "-C", str(root), "ls-files", "--cached", "--others", "--exclude-standard"],
            capture_output=True, text=True, check=False)
        tracked = listed.returncode == 0
    except OSError:
        tracked = False
    if tracked:
        paths = [Path(line) for line in listed.stdout.splitlines() if line.endswith(".lua")]
        paths = [p for p in paths if (root / p).is_file()]
    else:
        paths = [p.relative_to(root) for p in root.rglob("*.lua") if p.is_file()]
    skip, owned = ignored_dirs(root), installed_files(root)

    def wanted(path: Path) -> bool:
        folders = path.parts[:-1]
        if path.as_posix() in owned or any(part.startswith(".") for part in folders):
            return False
        inside = "/".join(folders) + "/"
        for entry in skip:
            if "/" in entry:
                if inside.startswith(entry + "/"):
                    return False
            elif any(fnmatch.fnmatchcase(part, entry) for part in folders):
                return False
        return True

    return sorted(p for p in paths if wanted(p))


def main(argv: list[str]) -> int:
    """Checks every Lua file below the directory named on the command line.

    Args:
        argv: The command-line arguments after the script name: at most one directory.

    Returns:
        The process exit status described in the file header.
    """
    root = Path(argv[0] if argv else ".")
    if not root.is_dir():
        print(f"check_lua_docs: not a directory: {root}", file=sys.stderr)
        return 2
    findings: list[str] = []
    files = lua_files(root)
    for rel in files:
        text = (root / rel).read_text(encoding="utf-8", errors="replace")
        findings += check_text(text, rel.as_posix())
    if findings:
        print("\n".join(findings))
    elif not files:
        print("lua docs: no files to check")
    else:
        print(f"lua docs: no findings ({len(files)} file{'' if len(files) == 1 else 's'})")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
