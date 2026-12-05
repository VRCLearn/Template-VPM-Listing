import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from tools.build_vpm_site import add_github_downloads, build, project_index, read_types, render_page


SOURCE_URL = "https://example.org/vpm/index.json?a=1&b=2"
PACKAGE = "com.example.package"


def index_for(versions):
    return {"name": "Unity package listing", "url": SOURCE_URL, "packages": {PACKAGE: {"versions": versions}}}


class BuildVpmSiteTests(unittest.TestCase):
    def test_stable_beats_prerelease_of_the_same_version_and_keeps_vpm_metadata(self):
        index = index_for({
            "1.10.0-alpha.2": {"displayName": "Preview"},
            "1.2.0": {"displayName": "Older"},
            "1.10.0": {
                "displayName": "Unity package",
                "vpmDependencies": {"com.vrchat.avatars": "^3.0.0", "com.vrchat.worlds": "^3.0.0"},
                "dependencies": {"com.unity.timeline": "1.0.0"},
                "author": {"name": "Author", "url": "https://example.org/author"},
                "url": "https://example.org/release.zip",
                "keywords": ["avatar", "tools"],
                "license": "MIT",
                "licensesUrl": "https://example.org/license",
            },
        })

        row, = project_index(index, {}, types={(PACKAGE, "1.10.0-alpha.2"): "worlds"})["packages"]
        self.assertEqual(row, {
            "id": PACKAGE,
            "displayName": "Unity package",
            "description": "",
            "version": "1.10.0",
            "downloadUrl": "https://example.org/release.zip",
            "authorName": "Author",
            "authorUrl": "https://example.org/author",
            "dependencies": {"com.vrchat.avatars": "^3.0.0", "com.vrchat.worlds": "^3.0.0"},
            "keywords": ["avatar", "tools"],
            "license": "MIT",
            "licenseUrl": "https://example.org/license",
            "type": "avatars",
        })

    def test_higher_prerelease_beats_older_stable_and_keeps_official_type(self):
        index = index_for({"0.9.0": {}, "1.0.0-beta.2": {}, "1.0.0-beta.10": {}, "1.0.0-beta.015": {}})
        with TemporaryDirectory() as scratch:
            types_path = Path(scratch) / "metadata.tsv"
            types_path.write_text(f"\n{PACKAGE}\t1.0.0-beta.10\tWorld\n", encoding="utf-8")
            data = project_index(index, {}, types=read_types(types_path))
        row, = data["packages"]
        self.assertEqual(row["version"], "1.0.0-beta.10")
        self.assertEqual(row["type"], "worlds")

    def test_equal_semver_precedence_prefers_the_official_selection(self):
        index = index_for({"1.0.0+first": {}, "1.0.0+second": {}, "0.9.0": {}})
        row, = project_index(index, {})["packages"]
        self.assertEqual(row["version"], "1.0.0+first")
        row, = project_index(index, {}, types={(PACKAGE, "1.0.0+second"): "worlds"})["packages"]
        self.assertEqual((row["version"], row["type"]), ("1.0.0+second", "worlds"))

    def test_repository_links_encode_the_real_index_url_and_reject_unsafe_urls(self):
        index = index_for({"1.0.0": {
            "url": "javascript:alert(1)",
            "author": {"name": "Author", "url": "https://user:password@example.org/"},
            "licensesUrl": "https://example.org\\@example.com/",
        }})
        config = {
            "url": "https://example.com/another-index.json",
            "author": {"name": "Publisher", "url": "https://example.org/", "email": "publisher@example.org"},
            "description": "Configured metadata",
            "infoLink": {"text": "Details", "url": "https://example.org/details"},
        }
        data = project_index(index, config)
        self.assertEqual(data["description"], "Configured metadata")
        self.assertEqual(data["publisher"], "Publisher")
        self.assertEqual(data["publisherEmail"], "publisher@example.org")
        self.assertEqual(data["informationUrl"], "https://example.org/details")
        self.assertEqual(data["sourceUrl"], SOURCE_URL)
        link = urlsplit(data["vccAddUrl"])
        self.assertEqual((link.scheme, link.netloc, link.path), ("vcc", "vpm", "/addRepo"))
        self.assertEqual(parse_qs(link.query), {"url": [SOURCE_URL]})
        self.assertNotIn("alcomdAddUrl", data)
        self.assertIn('title="publisher@example.org"', render_page({**data, "banner": ""}, "$publisher"))
        row, = data["packages"]
        self.assertFalse(row["downloadUrl"] or row["authorUrl"] or row["licenseUrl"])

    def test_info_link_uses_only_its_configured_url_text_and_icon(self):
        index = index_for({})
        template = '$information_url | $information_text | $information_icon'
        for info, expected in [
            ({"url": "https://github.com/owner/repo", "text": "Review <source>"},
             "https://github.com/owner/repo | Review &lt;source&gt; | github"),
            ({"url": "https://github.com.example.org/guide", "text": "Read the manual"},
             "https://github.com.example.org/guide | Read the manual | website"),
            ({"url": "https://example.org/guide"}, " |  | website"),
            ({"url": "javascript:alert(1)", "text": "Invalid address"}, " | Invalid address | website"),
            ({}, " |  | website"),
        ]:
            with self.subTest(info=info):
                data = project_index(index, {"infoLink": info})
                self.assertEqual(render_page({**data, "banner": ""}, template), expected)

    def test_theme_is_taken_from_source_metadata(self):
        index = index_for({})
        index["theme"] = {"variant": "monochrome"}
        self.assertNotIn("theme", project_index(index, {}))

        theme = {"color": "#5F8A62", "variant": "tonal-spot"}
        self.assertEqual(project_index(index, {"theme": theme})["theme"], theme)
        with self.assertRaisesRegex(ValueError, "theme must be an object"):
            project_index(index, {"theme": {"seed": "#5F8A62"}})

    def test_publisher_localizations_come_from_the_index_and_selected_package_version(self):
        package_localizations = {
            "en-GB": {"displayName": "Utilities"},
            "ja-JP": {"description": "ツールです。"},
            "zh-CN": {"displayName": "Tools"},
        }
        index = index_for({
            "1.0.0": {"displayName": "Old tools", "localizations": {"zh-CN": {"displayName": "旧工具"}}},
            "2.0.0": {"displayName": "Tools", "localizations": package_localizations},
        })
        index["description"] = "Indexed listing description"
        index["localizations"] = {"zh-CN": {"description": "示例软件包。"}}
        config = {
            "description": "Configuration description",
            "infoLink": {"url": "https://example.org/guide", "text": "Project guide"},
            "localizations": {"ja-JP": {"name": "設定のタイトル"}},
            "packages": [{"id": PACKAGE, "localizations": {"zh-CN": {"displayName": "配置工具"}}}],
        }
        raw = json.dumps(index, ensure_ascii=False, indent=2).encode("utf-8") + b"\r\n"
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            original = directory / "index.json"
            original.write_bytes(raw)
            source = directory / "source.json"
            source.write_text(json.dumps(config), encoding="utf-8")
            output = directory / "site"
            build(original, output, source)
            self.assertEqual((output / "index.json").read_bytes(), raw)
            module = (output / "listing-data.js").read_text(encoding="utf-8")
            page = json.loads(module.removeprefix("export default ").rstrip().removesuffix(";"))
            row, = page["packages"]
            self.assertEqual(page["description"], "Indexed listing description")
            self.assertEqual(page["localizations"], index["localizations"])
            self.assertEqual(page["informationText"], "Project guide")
            self.assertEqual(row["version"], "2.0.0")
            self.assertEqual(row["localizations"], package_localizations)

    def test_github_downloads_require_uploaded_assets_in_the_zip_release(self):
        releases = "https://github.com/Example/Tools/releases/download/"

        def asset(tag, name, *, state="uploaded", escaped_name=None):
            return {"name": name, "state": state, "browser_download_url": f"{releases}{tag}/{escaped_name or name}"}

        tag = "v1.0.0"
        zip_asset = asset(tag, "With space.zip", escaped_name="With%20space.zip")
        unity_asset = asset(tag, "With space.unitypackage", escaped_name="With%20space.unitypackage")
        only_zip = asset(tag, "only.zip")
        release = {"draft": False, "assets": [
            zip_asset, unity_asset, only_zip,
            asset("v0.9.0", "only.unitypackage"),
            asset(tag, "only.unitypackage", state="starter"),
            asset(tag, "Only.unitypackage"),
            asset(tag, "unlisted.unitypackage"),
        ]}
        packages = [
            {"downloadUrl": entry["browser_download_url"]}
            for entry in (zip_asset, only_zip, asset(tag, "unlisted.zip"))
        ]
        with patch("tools.build_vpm_site.urlopen") as request:
            request.return_value.__enter__.return_value.read.return_value = json.dumps(release).encode()
            add_github_downloads(packages, None)
        self.assertEqual(request.call_count, 1)
        self.assertEqual(request.call_args.args[0].full_url, "https://api.github.com/repos/example/tools/releases/tags/v1.0.0")
        self.assertEqual(packages[0]["unityPackageUrl"], unity_asset["browser_download_url"])
        self.assertNotIn("unityPackageUrl", packages[1])
        self.assertNotIn("unityPackageUrl", packages[2])

    def test_local_release_changes_only_the_website_data(self):
        base_url = "http://127.0.0.1:8000/demo/"
        index = index_for({"1.0.0": {"url": f"{base_url}releases/example.zip"}})
        index["url"] = f"{base_url}index.json"
        raw = json.dumps(index, indent=2).encode("utf-8") + b"\r\n"
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            original = directory / "index.json"
            original.write_bytes(raw)
            assets = directory / "assets"
            assets.mkdir()
            (assets / "example.zip").touch()
            for name in ("zip-only", "both"):
                if name == "both":
                    (assets / "example.unitypackage").touch()
                output = directory / name
                build(original, output, local_release=assets)
                self.assertEqual((output / "index.json").read_bytes(), raw)
                module = (output / "listing-data.js").read_text(encoding="utf-8")
                row, = json.loads(module.removeprefix("export default ").rstrip().removesuffix(";"))["packages"]
                expected = f"{base_url}releases/example.unitypackage" if name == "both" else None
                self.assertEqual(row.get("unityPackageUrl"), expected)

    def test_site_keeps_the_complete_vpm_index_and_escapes_html(self):
        index = index_for({"1.0.0": {"displayName": "<Unity>", "url": "https://example.org/release.zip"}, "0.1.0": {}})
        index["name"] = "<VPM>"
        raw = json.dumps(index, indent=2).encode("utf-8") + b"\r\n"
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            original = directory / "index.json"
            original.write_bytes(raw)
            for name in ("first", "second"):
                output = directory / name
                build(original, output)
                self.assertEqual((output / "index.json").read_bytes(), raw)
                page = (output / "index.html").read_text(encoding="utf-8")
                self.assertIn("&lt;VPM&gt;", page)
                self.assertIn("&lt;Unity&gt;", page)
                self.assertNotIn("<Unity>", page)
            self.assertEqual(
                (directory / "first/listing-data.js").read_bytes(),
                (directory / "second/listing-data.js").read_bytes(),
            )


if __name__ == "__main__":
    unittest.main()
