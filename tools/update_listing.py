"""Check or update the shared listing workflow in one or more local checkouts."""

import argparse
from pathlib import Path
import re
import subprocess


REPOSITORY = "VRCLearn/Template-VPM-Listing"
WORKFLOW = f"{REPOSITORY}/.github/workflows/publish-listing.yml"
PIN = re.compile(
    rf"""(?m)^[ \t]+uses:[ \t]+(?P<quote>['"]?){re.escape(WORKFLOW)}@"""
    r"(?P<sha>[0-9a-f]{40})(?P=quote)[ \t]*(?:[ \t]#[^\r\n]*)?\r?$"
)


def locate(root):
    folder = root / ".github/workflows"
    matches = []
    for path in sorted(folder.glob("*.y*ml")):
        if path.suffix not in {".yaml", ".yml"}:
            continue
        if path.is_symlink() or not path.resolve().is_relative_to(root):
            raise ValueError(f"Refusing linked workflow outside the checkout or a symlink: {path}")
        text = path.read_bytes().decode("utf-8")
        for match in PIN.finditer(text):
            matches.append((path, text, match))
    if len(matches) != 1:
        raise ValueError(f"{root}: expected one full SHA for {WORKFLOW}, found {len(matches)}")
    return matches[0]


def update(roots, revision, apply=False):
    if not re.fullmatch("[0-9a-f]{40}", revision):
        raise ValueError("Use a full 40-character commit SHA")
    plans = [locate(root) for root in dict.fromkeys(path.resolve() for path in roots)]
    for path, text, match in plans:
        current = match["sha"]
        if current == revision:
            print(f"{path}: up to date")
            continue
        print(f"{path}: https://github.com/{REPOSITORY}/compare/{current}...{revision}")
        if apply:
            start, end = match.span("sha")
            path.write_bytes((text[:start] + revision + text[end:]).encode("utf-8"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repositories", nargs="*", type=Path, default=[Path.cwd()])
    parser.add_argument("--revision", help="Reviewed template commit (defaults to remote HEAD when checking)")
    parser.add_argument("--apply", action="store_true", help="Update local files without staging or committing")
    args = parser.parse_args()
    if args.apply and not args.revision:
        parser.error("--apply requires --revision with the full reviewed SHA")
    try:
        revision = args.revision
        if revision is None:
            result = subprocess.check_output(
                ["git", "ls-remote", "--exit-code", f"https://github.com/{REPOSITORY}.git", "HEAD"], text=True
            )
            revision = result.partition("\t")[0]
        update(args.repositories, revision, args.apply)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
