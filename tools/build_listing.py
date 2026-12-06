"""Build the VPM index and Material site for Pages or a local preview."""

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from build_vpm_site import SITE, build


ROOT = Path(__file__).resolve().parents[1]
# PackageBuilder skips releases already recorded in this index on a CI host.
EMPTY_INDEX_URL = (
    "https://raw.githubusercontent.com/VRCLearn/HierarchyDecorator/"
    "e58006ef02251f8ec5cc04c929e30a615148d62b/.github/vpm/empty-index.json"
)
PACKAGE_TYPES = r"""{{ for package in packages }}
{{ package.Name }}{{ "\t" }}{{ package.Version }}{{ "\t" }}{{ package.Type }}
{{ end }}
"""


def build_listing(source, generator, output, local_release=None):
    if output.exists() or output.is_symlink() or output.resolve().is_relative_to(SITE):
        raise ValueError("Choose a new output directory outside site/")
    if not (generator / "PackageBuilder/PackageBuilder.csproj").is_file():
        raise ValueError("--generator must point to the official package-list-action checkout")
    output.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="vpm-index-") as scratch:
        work = Path(scratch)
        upstream = work / "upstream"
        shutil.copytree(generator, upstream, ignore=shutil.ignore_patterns(".git", "obj", "bin"))
        patch = ROOT / ".github/patches/capture-vpm-manifest.patch"
        subprocess.run(["git", "apply", str(patch)], cwd=upstream, check=True)

        input_dir = work / "source"
        website = input_dir / "Website"
        website.mkdir(parents=True)
        shutil.copyfile(source, input_dir / "source.json")
        (website / "index.html").touch()
        # The official renderer classifies each package in the listing.
        (website / "app.js").write_text(PACKAGE_TYPES, encoding="utf-8")
        index_dir = work / "index"
        manifests = work / "manifests"
        index_dir.mkdir()
        manifests.mkdir()
        subprocess.run(
            [
                "dotnet", "run", "--project", "PackageBuilder/PackageBuilder.csproj",
                "--framework", "net8.0", "-p:TargetFrameworks=net8.0", "--", "BuildRepoListing",
                "--root", str(upstream), "--package-listing-source-folder", str(input_dir),
                "--list-publish-directory", str(index_dir), "--current-listing-url", EMPTY_INDEX_URL,
            ],
            cwd=upstream,
            env={**os.environ, "VPM_INDEX_MANIFEST_DIR": str(manifests)},
            check=True,
        )
        index = index_dir / "index.json"
        subprocess.run(
            [
                sys.executable, "-B", str(ROOT / "tools/localize_vpm_index.py"),
                "--source", str(source), "--index", str(index), "--manifests", str(manifests),
            ],
            check=True,
        )
        with tempfile.TemporaryDirectory(prefix=".vpm-catalog-", dir=output.parent) as stage:
            site = Path(stage) / "site"
            build(
                index, site, source, index_dir / "app.js",
                github_releases=local_release is None, local_release=local_release,
            )
            subprocess.run(["node", str(ROOT / "tools/build-material.mjs"), str(site.resolve())], check=True)
            site.rename(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path, help="listing source.json")
    parser.add_argument("--generator", required=True, type=Path, help="unmodified package-list-action checkout")
    parser.add_argument("--output", required=True, type=Path, help="new site output directory")
    parser.add_argument("--local-release", type=Path, help="directory serving attachments for a loopback preview")
    args = parser.parse_args()
    try:
        build_listing(args.source, args.generator, args.output, args.local_release)
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"VPM listing build failed: {error}\n")
    print(f"Built VPM package listing in {args.output}")


if __name__ == "__main__":
    main()
