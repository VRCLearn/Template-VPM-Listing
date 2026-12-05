"""Build and verify the VRCLearn VPM listing's three first-party examples."""

import argparse
import gzip
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import tarfile
import tempfile
from urllib.parse import urljoin, urlsplit
from uuid import NAMESPACE_URL, uuid5
from zipfile import BadZipFile, ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parents[1]
REPOSITORY_URL = "https://github.com/VRCLearn/Template-VPM-Listing"
VERSION = "1.1.0"
STABLE_VERSION = re.compile(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}")
CHECKSUMS = "SHA256SUMS.txt"
MANIFEST = "package.json"
SDK_RANGE = ">=3.10.4 <4.0.0"
EXAMPLES = (
    ("avatar", "Avatar", "virtual avatar projects", "com.vrchat.avatars"),
    ("world", "World", "world projects", "com.vrchat.worlds"),
    ("general", "General", "general Unity projects", None),
)


def encode_json(value):
    return (json.dumps(value, indent=4) + "\n").encode("utf-8")


def package_url(package_id, version):
    return f"{REPOSITORY_URL}/releases/download/{version}/{package_id}-{version}.zip"


def manifests():
    localized_descriptions = json.loads((ROOT / "examples/demo-package-localizations.json").read_bytes())
    for kind, title, projects, sdk in EXAMPLES:
        name = f"com.vrclearn.template-vpm-listing.{kind}-example"
        display_name = f"VRCLearn {title} Example"
        description = f"An empty VPM example for {projects}. Contains only package metadata."
        folder = f"Assets/VRCLearn/VPMListingExamples/{title}"
        guid = uuid5(NAMESPACE_URL, f"{REPOSITORY_URL}#{folder}").hex
        manifest = {
            "name": name,
            "displayName": display_name,
            "version": VERSION,
            "unity": "2022.3",
            "description": description,
            "localizations": {
                locale: {"displayName": display_name, "description": localized_description}
                for locale, localized_description in {"en-US": description, **localized_descriptions[kind]}.items()
            },
            "author": {"name": "VRCLearn", "email": "vpm@vrclearn.com", "url": "https://github.com/VRCLearn"},
            "license": "AGPL-3.0-only",
            "url": package_url(name, VERSION),
            "legacyFolders": {folder: guid},
        }
        if sdk:
            manifest["vpmDependencies"] = {sdk: SDK_RANGE}
        yield manifest


def stem(manifest):
    return f"{manifest['name']}-{manifest['version']}"


def unity_records(manifest, package_bytes):
    (folder, folder_guid), = manifest["legacyFolders"].items()
    package_path = f"{folder}/{MANIFEST}"
    package_guid = uuid5(NAMESPACE_URL, f"{REPOSITORY_URL}#{package_path}").hex
    return {
        folder_guid: None,
        f"{folder_guid}/pathname": folder.encode("utf-8"),
        f"{folder_guid}/asset.meta": (
            f"fileFormatVersion: 2\nguid: {folder_guid}\nfolderAsset: yes\n"
            "DefaultImporter:\n  externalObjects: {}\n"
        ).encode("utf-8"),
        package_guid: None,
        f"{package_guid}/pathname": package_path.encode("utf-8"),
        f"{package_guid}/asset.meta": (
            f"fileFormatVersion: 2\nguid: {package_guid}\n"
            "PackageManifestImporter:\n  externalObjects: {}\n"
        ).encode("utf-8"),
        f"{package_guid}/asset": package_bytes,
    }


def write_unitypackage(path, records):
    with path.open("xb") as raw, gzip.GzipFile(
        filename="archtemp.tar", mode="wb", fileobj=raw, mtime=0
    ) as compressed, tarfile.open(fileobj=compressed, mode="w", format=tarfile.USTAR_FORMAT) as archive:
        for name, data in records.items():
            member = tarfile.TarInfo(name)
            if data is None:
                member.type, member.mode = tarfile.DIRTYPE, 0o755
                archive.addfile(member)
            else:
                member.size, member.mode = len(data), 0o644
                archive.addfile(member, BytesIO(data))


def expected_assets():
    return {
        stem(manifest) + suffix
        for manifest in manifests()
        for suffix in (".zip", ".unitypackage", ".package.json")
    }


def checksums(assets):
    return "".join(
        f"{sha256((assets / name).read_bytes()).hexdigest()}  {name}\n"
        for name in sorted(expected_assets())
    ).encode("ascii")


def build(assets):
    if assets.exists() or assets.is_symlink():
        raise ValueError("Choose a new release output directory")
    assets.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=assets.parent, prefix=".demo-release-") as temporary:
        staged = Path(temporary) / "assets"
        staged.mkdir()
        for manifest in manifests():
            base = stem(manifest)
            package_bytes = encode_json(manifest)
            (staged / f"{base}.package.json").write_bytes(package_bytes)
            with ZipFile(staged / f"{base}.zip", "x") as archive:
                archive.writestr(ZipInfo(MANIFEST), package_bytes)
            write_unitypackage(staged / f"{base}.unitypackage", unity_records(manifest, package_bytes))
        (staged / CHECKSUMS).write_bytes(checksums(staged))
        verify(staged)
        staged.rename(assets)


def verify_unitypackage(path, expected):
    with path.open("rb") as raw:
        header = raw.read(23)
    if header[:4] != b"\x1f\x8b\x08\x08" or header[10:] != b"archtemp.tar\x00":
        raise ValueError(f"{path.name} must use the Unity gzip header")
    with tarfile.open(path, "r:gz") as archive:
        members = archive.getmembers()
        if sorted(member.name for member in members) != sorted(expected):
            raise ValueError(f"Unexpected Unity assets in {path.name}")
        for member in members:
            data = expected[member.name]
            matching = member.isdir() if data is None else (
                member.isfile() and archive.extractfile(member).read() == data
            )
            if not matching:
                raise ValueError(f"{path.name} has an unexpected entry at {member.name}")


def verify(assets):
    files = list(assets.iterdir())
    if {file.name for file in files} != expected_assets() | {CHECKSUMS} or any(
        not file.is_file() or file.is_symlink() for file in files
    ):
        raise ValueError("Expected three VPM ZIPs, three UnityPackages, three manifests and SHA256SUMS.txt")
    if (assets / CHECKSUMS).read_bytes() != checksums(assets):
        raise ValueError("SHA256SUMS.txt must match all nine package attachments")
    for manifest in manifests():
        base = stem(manifest)
        package_bytes = (assets / f"{base}.package.json").read_bytes()
        if json.loads(package_bytes) != manifest:
            raise ValueError(f"The standalone manifest differs from the {base} example")
        with ZipFile(assets / f"{base}.zip") as archive:
            if archive.namelist() != [MANIFEST] or archive.read(MANIFEST) != package_bytes:
                raise ValueError(f"{base}.zip must contain only the matching root {MANIFEST}")
        verify_unitypackage(assets / f"{base}.unitypackage", unity_records(manifest, package_bytes))


def demo_config():
    config = json.loads((ROOT / "source.json").read_bytes())
    config["infoLink"] = {"text": "View on GitHub", "url": REPOSITORY_URL}
    return config


def write_config(output, versions=(VERSION,)):
    if not versions or any(not STABLE_VERSION.fullmatch(version) for version in versions):
        raise ValueError("Demo release versions must use stable, bare SemVer tags")
    config = demo_config()
    config["packages"] = [
        {"id": manifest["name"], "releases": [package_url(manifest["name"], version) for version in versions]}
        for manifest in manifests()
    ]
    output.write_bytes(encode_json(config))


def preview_index(assets, output, base_url):
    verify(assets)
    url = urlsplit(base_url)
    if url.scheme not in {"http", "https"} or not url.netloc or url.query or url.fragment:
        raise ValueError("Set a preview base URL using HTTP or HTTPS")
    base = base_url.rstrip("/") + "/"
    index = demo_config()
    index.pop("githubRepos", None)
    index["url"] = urljoin(base, "index.json")
    index["packages"] = {}
    for manifest in manifests():
        archive = f"{stem(manifest)}.zip"
        entry = {
            **manifest,
            "url": urljoin(base, f"releases/{archive}"),
            "zipSHA256": sha256((assets / archive).read_bytes()).hexdigest(),
        }
        index["packages"][manifest["name"]] = {"versions": {manifest["version"]: entry}}
    output.write_bytes(encode_json(index))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("build").add_argument("--output", type=Path, required=True)
    commands.add_parser("verify").add_argument("--assets", type=Path, required=True)
    config = commands.add_parser("config")
    config.add_argument("--output", type=Path, required=True)
    config.add_argument("--version", dest="versions", action="append", help="published demo version to include")
    preview = commands.add_parser("preview-index")
    preview.add_argument("--assets", type=Path, required=True)
    preview.add_argument("--output", type=Path, required=True)
    preview.add_argument("--base-url", required=True, help="HTTP site root serving attachments under releases/")
    args = parser.parse_args()
    try:
        if args.command == "build":
            build(args.output)
        elif args.command == "verify":
            verify(args.assets)
        elif args.command == "config":
            write_config(args.output, args.versions or (VERSION,))
        else:
            preview_index(args.assets, args.output, args.base_url)
    except (OSError, ValueError, BadZipFile, tarfile.TarError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
