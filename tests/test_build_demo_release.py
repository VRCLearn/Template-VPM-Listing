from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from tools import build_demo_release as demo
from tools.build_vpm_site import project_index


class BuildDemoReleaseTests(unittest.TestCase):
    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.assets = self.root / "assets"
        demo.build(self.assets)

    def test_stage_produces_ten_reproducible_attachments(self):
        other = self.root / "other"
        demo.build(other)
        self.assertEqual(len(list(self.assets.iterdir())), 10)
        self.assertEqual(len((self.assets / "SHA256SUMS.txt").read_text().splitlines()), 9)
        for file in self.assets.iterdir():
            self.assertEqual(file.read_bytes(), (other / file.name).read_bytes(), file.name)

    def test_corrupt_attachment_is_rejected_even_with_updated_checksums(self):
        path = next(self.assets.glob("*.zip"))
        path.unlink()
        with ZipFile(path, "x") as archive:
            archive.writestr("package.json", b"{}")
        with self.assertRaisesRegex(ValueError, "SHA256SUMS"):
            demo.verify(self.assets)
        (self.assets / demo.CHECKSUMS).write_bytes(demo.checksums(self.assets))
        with self.assertRaisesRegex(ValueError, "matching root package.json"):
            demo.verify(self.assets)

    def test_local_index_preserves_types_and_hashes_and_uses_local_downloads(self):
        index_path = self.root / "index.json"
        origin = "http://127.0.0.1:8000/"
        demo.preview_index(self.assets, index_path, origin)
        index = json.loads(index_path.read_bytes())
        self.assertEqual(index["url"], f"{origin}index.json")
        self.assertEqual(set(index["localizations"]), {"zh-CN", "ja-JP"})
        for localized in index["localizations"].values():
            self.assertNotEqual(localized["name"], index["name"])
            self.assertNotEqual(localized["description"], index["description"])
        self.assertEqual([record["type"] for record in project_index(index, {})["packages"]], [
            "avatars", "worlds", "any",
        ])
        for package_id, versions in index["packages"].items():
            version, = versions["versions"]
            self.assertEqual(version, demo.VERSION)
            name = f"{package_id}-{version}"
            index_entry = versions["versions"][version]
            self.assertEqual(index_entry["url"], f"{origin}releases/{name}.zip")
            self.assertEqual(index_entry["zipSHA256"], sha256((self.assets / f"{name}.zip").read_bytes()).hexdigest())
            localized = index_entry["localizations"]
            self.assertEqual(set(localized), {"en-US", "zh-CN", "ja-JP"})
            for locale, fields in localized.items():
                self.assertEqual(fields["displayName"], index_entry["displayName"])
                if locale == "en-US":
                    self.assertEqual(fields["description"], index_entry["description"])
                else:
                    self.assertNotEqual(fields["description"], index_entry["description"])

    def test_listing_source_points_to_each_self_published_zip(self):
        config_path = self.root / "source.json"
        demo.write_config(config_path, ("1.0.0", demo.VERSION))
        config = json.loads(config_path.read_bytes())
        self.assertEqual(config["githubRepos"], [])
        self.assertEqual(len(config["packages"]), 3)
        for package in config["packages"]:
            name = f"{package['id']}-{demo.VERSION}"
            manifest = json.loads((self.assets / f"{name}.package.json").read_bytes())
            self.assertEqual(package["releases"], [
                f"https://github.com/VRCLearn/Template-VPM-Listing/releases/download/1.0.0/{package['id']}-1.0.0.zip",
                f"https://github.com/VRCLearn/Template-VPM-Listing/releases/download/{demo.VERSION}/{name}.zip",
            ])
            self.assertEqual(package["releases"][-1], manifest["url"])
