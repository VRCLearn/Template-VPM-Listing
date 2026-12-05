"""Build the static package directory around an existing VPM index."""

import argparse
from html import escape
import json
import os
from pathlib import Path
import re
import shutil
from string import Template
import sys
import tempfile
from urllib.parse import quote, unquote, urlencode, urljoin, urlsplit
from urllib.request import Request, urlopen


SITE = Path(__file__).resolve().parents[1] / "site"
SEMVER = re.compile(
    r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)"
    r"(?:-([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?"
    r"(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?"
)
BANNER_TYPES = {".avif", ".gif", ".jpeg", ".jpg", ".png", ".webp"}
PACKAGE_TYPES = {"Avatar": "avatars", "World": "worlds", "Any": "any"}
RELEASE_PATH = re.compile(r"/([A-Za-z0-9-]+)/([A-Za-z0-9_.-]+)/releases/download/([^/]+)/[^/]+")


def text(value):
    return value.strip() if isinstance(value, str) else ""


def web_url(value):
    value = text(value)
    if any(char.isspace() or ord(char) < 32 or ord(char) == 127 or char == "\\" for char in value):
        return ""
    try:
        parsed = urlsplit(value)
        if (parsed.scheme in {"http", "https"} and parsed.hostname and parsed.username is None
                and (parsed.port is None or parsed.port > 0)):
            return value
    except ValueError:
        pass
    return ""


def mapping(value):
    return value if isinstance(value, dict) else {}


def read_object(raw, label):
    value = json.loads(raw)
    if not isinstance(value, dict):
        raise ValueError(f"{label} must be a JSON object")
    return value


def github_release(download_url):
    url = urlsplit(download_url)
    if url.scheme != "https" or url.netloc.lower() != "github.com":
        return None
    match = RELEASE_PATH.fullmatch(url.path)
    if match and match[2] not in {".", ".."}:
        return match[1].lower(), match[2].lower(), unquote(match[3])
    return None


def unitypackage_downloads(assets):
    urls = {}
    for asset in assets:
        name = asset.get("name")
        if isinstance(name, str) and asset.get("state") == "uploaded" and (url := web_url(asset.get("browser_download_url"))):
            urls[name] = url
    return {
        url: urls[unity_name]
        for name, url in urls.items()
        if name.endswith(".zip") and (unity_name := name.removesuffix(".zip") + ".unitypackage") in urls
    }


def github_assets(release, token):
    owner, repo, tag = release
    api_url = f"https://api.github.com/repos/{owner}/{repo}/releases/tags/{quote(tag, safe='')}"
    request = Request(api_url, headers={"Accept": "application/vnd.github+json", "User-Agent": "VRCLearn-VPM-Listing"})
    if token:
        request.add_unredirected_header("Authorization", f"Bearer {token}")
    try:
        with urlopen(request, timeout=10) as response:
            data = read_object(response.read(), "GitHub release")
    except (OSError, ValueError) as error:
        print(f"Could not read release attachments for {owner}/{repo} at {tag!r}: {error}", file=sys.stderr)
        return []
    assets = data.get("assets")
    if data.get("draft") is not False or not isinstance(assets, list):
        return []
    return [
        asset for asset in assets
        if isinstance(asset, dict) and github_release(web_url(asset.get("browser_download_url"))) == release
    ]


def add_github_downloads(packages, token):
    downloads_by_release = {}
    for package in packages:
        zip_url = package["downloadUrl"]
        if release := github_release(zip_url):
            if release not in downloads_by_release:
                downloads_by_release[release] = unitypackage_downloads(github_assets(release, token))
            if url := downloads_by_release[release].get(zip_url):
                package["unityPackageUrl"] = url


def add_local_downloads(data, directory):
    source_url = data["sourceUrl"]
    if urlsplit(source_url).hostname not in {"127.0.0.1", "localhost", "::1"}:
        raise ValueError("Local release preview requires a loopback VPM index URL")
    base_url = urljoin(source_url, "releases/")
    downloads = unitypackage_downloads(
        {"name": path.name, "state": "uploaded", "browser_download_url": urljoin(base_url, quote(path.name, safe=""))}
        for path in directory.iterdir() if path.is_file()
    )
    for package in data["packages"]:
        if url := downloads.get(package["downloadUrl"]):
            package["unityPackageUrl"] = url


def semver_order(version):
    match = SEMVER.fullmatch(version)
    if not match:
        return None
    prerelease = match[4].split(".") if match[4] else []
    if any(part.isdigit() and len(part) > 1 and part.startswith("0") for part in prerelease):
        return None
    order = tuple((0, int(part)) if part.isdigit() else (1, part) for part in prerelease)
    return int(match[1]), int(match[2]), int(match[3]), not prerelease, order


def read_types(path):
    types = {}
    for row in path.read_text(encoding="utf-8").splitlines():
        if not row.strip():
            continue
        package_id, version, package_type = row.split("\t")
        types[(package_id, version)] = PACKAGE_TYPES[package_type]
    return types


def project_package(package_id, package, types):
    versions = mapping(mapping(package).get("versions"))
    candidates = [
        (sort_key, version, manifest)
        for version, manifest in versions.items()
        if isinstance(manifest, dict) and (sort_key := semver_order(version)) is not None
    ]
    if not candidates:
        return None
    _, version, manifest = max(candidates, key=lambda release: (release[0], (package_id, release[1]) in types))
    author = manifest.get("author")
    dependencies = {
        name: value for name, value in mapping(manifest.get("vpmDependencies")).items()
        if isinstance(value, str)
    }
    keywords = manifest.get("keywords")
    package_type = "any"
    if "com.vrchat.avatars" in dependencies:
        package_type = "avatars"
    elif "com.vrchat.worlds" in dependencies:
        package_type = "worlds"

    result = {
        "id": package_id,
        "displayName": text(manifest.get("displayName")) or package_id,
        "description": text(manifest.get("description")),
        "version": version,
        "downloadUrl": web_url(manifest.get("url")),
        "authorName": text(mapping(author).get("name")) or text(author),
        "authorUrl": web_url(mapping(author).get("url")),
        "dependencies": dependencies,
        "keywords": [text(value) for value in keywords if text(value)] if isinstance(keywords, list) else [],
        "license": text(manifest.get("license")),
        "licenseUrl": web_url(manifest.get("licensesUrl")),
        "type": types.get((package_id, version), package_type),
    }
    if localizations := mapping(manifest.get("localizations")):
        result["localizations"] = localizations
    return result


def project_index(index, config, types=None):
    packages = index.get("packages")
    if not isinstance(packages, dict):
        raise ValueError("VPM index packages must be an object")
    source_url = web_url(index.get("url")) or web_url(config.get("url"))
    if not source_url:
        raise ValueError("Set the public VPM index URL in index.json or source.json")
    info = mapping(config.get("infoLink")) or mapping(index.get("infoLink"))
    config_author, index_author = config.get("author"), index.get("author")
    publisher = text(mapping(config_author).get("name")) or text(config_author)
    publisher_url = web_url(mapping(config_author).get("url"))
    publisher_email = text(mapping(config_author).get("email")) or text(mapping(index_author).get("email"))
    add_query = urlencode({"url": source_url}, quote_via=quote)
    package_types = {} if types is None else types

    result = {
        "name": text(index.get("name")) or text(config.get("name")),
        "description": text(index.get("description")) or text(config.get("description")),
        "sourceUrl": source_url,
        "vccAddUrl": f"vcc://vpm/addRepo?{add_query}",
        "publisher": publisher or text(mapping(index_author).get("name")) or text(index_author),
        "publisherUrl": publisher_url or web_url(mapping(index_author).get("url")) or web_url(index.get("authorUrl")),
        "publisherEmail": publisher_email,
        "informationUrl": web_url(info.get("url")),
        "informationText": text(info.get("text")),
        "packages": [
            entry for package_id, package in packages.items()
            if (entry := project_package(package_id, package, package_types)) is not None
        ],
    }
    if localizations := mapping(index.get("localizations")):
        result["localizations"] = localizations
    if "theme" in config:
        theme = config["theme"]
        if not isinstance(theme, dict) or theme.keys() - {"color", "variant"}:
            raise ValueError("theme must be an object containing only color and variant")
        result["theme"] = theme
    return result


def prepare_banner(value, source_directory, staged):
    if not isinstance(value, str) or not value:
        return ""
    if remote := web_url(value):
        return remote
    relative = Path(value)
    source = (source_directory / relative).resolve()
    suffix = source.suffix.lower()
    if relative.is_absolute() or not source.is_relative_to(source_directory) or suffix not in BANNER_TYPES:
        raise ValueError("bannerUrl must be an HTTP(S) URL or a raster image in the listing directory")
    if not source.is_file():
        raise ValueError(f"Listing banner does not exist: {relative}")
    output = staged / "assets" / f"banner{suffix}"
    output.parent.mkdir(exist_ok=True)
    shutil.copyfile(source, output)
    return output.relative_to(staged).as_posix()


def render_page(data, html):
    publisher = escape(data["publisher"])
    publisher_tooltip = f' title="{escape(data["publisherEmail"])}"' if data["publisherEmail"] else ""
    if publisher and data["publisherUrl"]:
        publisher = f'<a href="{escape(data["publisherUrl"])}"{publisher_tooltip}>{publisher}</a>'
    elif publisher and publisher_tooltip:
        publisher = f'<span{publisher_tooltip}>{publisher}</span>'
    information_text = data["informationText"]
    information_url = data["informationUrl"] if information_text else ""
    information_host = urlsplit(information_url).hostname or ""
    information_icon = (
        "github" if information_host == "github.com" or information_host.endswith(".github.com") else "website"
    )
    banner = f'<img class="listing-banner" src="{escape(data["banner"])}" alt="">' if data["banner"] else ""
    package_links = "".join(
        f'<li><a href="{escape(package["downloadUrl"])}">{escape(package["displayName"])}</a></li>'
        for package in data["packages"] if package["downloadUrl"]
    )
    return Template(html).substitute(
        listing_name=escape(data["name"]),
        listing_description=escape(data["description"]),
        source_url=escape(data["sourceUrl"]),
        vcc_add_url=escape(data["vccAddUrl"]),
        publisher=publisher,
        information_url=escape(information_url),
        information_text=escape(information_text),
        information_icon=information_icon,
        asset_banner=banner,
        noscript_package_links=package_links,
    )


def build(index_path, output, config_path=None, types_path=None, *, github_releases=False, local_release=None):
    if output.exists() or output.is_symlink() or output.resolve().is_relative_to(SITE):
        raise ValueError("Choose a new output directory outside site/")
    raw_index = index_path.read_bytes()
    index = read_object(raw_index, "VPM index")
    config = read_object(config_path.read_bytes(), "Listing source") if config_path else {}
    data = project_index(index, config, read_types(types_path) if types_path else None)
    if github_releases:
        add_github_downloads(data["packages"], os.getenv("GITHUB_TOKEN"))
    if local_release is not None:
        add_local_downloads(data, local_release)
    source_directory = (config_path or index_path).resolve().parent
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent, prefix=".vpm-listing-") as temporary:
        staged = Path(temporary) / "site"
        shutil.copytree(SITE, staged, ignore=shutil.ignore_patterns("material.js"))
        data["banner"] = prepare_banner(config.get("bannerUrl") or index.get("bannerUrl"), source_directory, staged)
        html = staged / "index.html"
        html.write_text(render_page(data, html.read_text(encoding="utf-8")), encoding="utf-8")
        (staged / "listing-data.js").write_text(f"export default {json.dumps(data, indent=4)};\n", encoding="utf-8")
        (staged / "index.json").write_bytes(raw_index)
        staged.rename(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index", type=Path, required=True, help="existing VPM index.json")
    parser.add_argument("--config", type=Path, help="listing metadata (default: source.json if present)")
    parser.add_argument("--types", type=Path, help="optional classifications from the official VPM generator")
    parser.add_argument("--output", type=Path, required=True, help="new directory for the website")
    releases = parser.add_mutually_exclusive_group()
    releases.add_argument("--github-releases", action="store_true", help="read GitHub Release attachments for ZIP downloads")
    releases.add_argument("--local-release", type=Path, help="asset directory for a loopback preview's releases/ URL")
    args = parser.parse_args()
    try:
        config = args.config
        if config is None and Path("source.json").is_file():
            config = Path("source.json")
        build(args.index, args.output, config, args.types, github_releases=args.github_releases, local_release=args.local_release)
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"VPM site build failed: {error}\n")
    print(f"Built VPM package listing in {args.output}")


if __name__ == "__main__":
    main()
