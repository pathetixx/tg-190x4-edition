"""Finds mod code that still uses identifiers upstream deleted.

Git merges an upstream deletion and a mod usage without a conflict, so the
only signal is a compile error two hours into the build. Comparing what the
range removed against what the mod references catches it in seconds.
"""

from pathlib import Path
import re
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
MOD_PATH = "Telegram/SourceFiles/ayu"
VENDORED = ":(exclude)Telegram/SourceFiles/ayu/libs"
SEARCH_PATHS = ("Telegram/SourceFiles", "Telegram/Resources")
IDENTIFIER = re.compile(r"\b[A-Za-z_][A-Za-z0-9_]{4,}\b")
LINE_COMMENT = re.compile(r"//.*")
BLOCK_COMMENT = re.compile(r"/\*.*?\*/")
COMMENT_LINE = re.compile(r"\s*(\*|/\*|//)")
NOT_A_TYPE = (
    "return", "else", "case", "delete", "new", "throw", "goto",
    "co_return", "co_yield", "co_await", "not", "and", "or")


def git(*args):
    result = subprocess.run(
        ("git",) + args,
        cwd=ROOT,
        capture_output=True,
        text=True)
    return result.stdout


def code_only(line):
    """Prose in a comment is not a symbol reference; the regex cannot tell."""
    if COMMENT_LINE.match(line):
        return ""
    return LINE_COMMENT.sub("", BLOCK_COMMENT.sub("", line))


def removed_identifiers(base, upstream):
    diff = git("diff", "-U0", base, upstream, "--", *SEARCH_PATHS)
    removed, added = set(), set()
    for line in diff.splitlines():
        if line.startswith("-") and not line.startswith("---"):
            removed |= set(IDENTIFIER.findall(code_only(line[1:])))
        elif line.startswith("+") and not line.startswith("+++"):
            added |= set(IDENTIFIER.findall(code_only(line[1:])))
    return removed - added


def mod_identifiers():
    listing = git("grep", "-hIo", "-E", IDENTIFIER.pattern, "--", MOD_PATH, VENDORED)
    return set(listing.split())


def defined_in_mod(name):
    """A local the mod declares itself is not an upstream symbol it lost."""
    declaration = re.compile(
        r"(?<![\w.>:])(?!(?:" + "|".join(NOT_A_TYPE) + r")\b)"
        r"[A-Za-z_][\w:]*(?:<(?:[^;()]|\([^;()]*\))*>)?[\s*&]+" + re.escape(name)
        + r"\s*(?:=|;|\{|\[)")
    listing = git("grep", "-hIw", "--", name, MOD_PATH, VENDORED)
    return any(declaration.search(code_only(line)) for line in listing.splitlines())


def main():
    if len(sys.argv) != 3:
        print("usage: check_removed_symbols.py <base-ref> <upstream-ref>")
        return 2
    base, upstream = sys.argv[1], sys.argv[2]

    suspects = sorted(removed_identifiers(base, upstream) & mod_identifiers())
    orphans = []
    for name in suspects:
        files = git("grep", "-l", "--", name, *SEARCH_PATHS).split()
        if [path for path in files if f"{MOD_PATH}/" not in path]:
            continue
        if not defined_in_mod(name):
            orphans.append(name)

    print(f"identifiers removed upstream and referenced by the mod: {len(suspects)}")
    if orphans:
        for name in orphans:
            print(f"[ERROR] {name} is used only by mod code and defined nowhere")
        return 1
    print("all references resolve in the mod or the rest of the tree")
    return 0


if __name__ == "__main__":
    sys.exit(main())
