import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from tools.localize_vpm_index import (
    LISTING_FIELDS, PACKAGE_FIELDS, apply_localizations, read_object, validate_localizations,
)


PACKAGE = "com.example.tools"
DIGESTS = {"1.0.0": "a" * 64, "2.0.0": "b" * 64}


def official_index():
    return {
        "name": "Example VPM Listing",
        "packages": {
            PACKAGE: {
                "versions": {
                    version: {
                        "name": PACKAGE,
                        "version": version,
                        "displayName": "Example Tools",
                        "description": "Tools for Unity projects.",
                        "url": f"https://example.org/{version}.zip",
                        "zipSHA256": digest,
                    }
                    for version, digest in DIGESTS.items()
                },
            },
        },
    }


class LocalizeVpmIndexTests(unittest.TestCase):
    def setUp(self):
        workspace = TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.directory = Path(workspace.name)
        self.manifests = self.directory / "manifests"
        self.manifests.mkdir()

    def capture(self, version, **fields):
        path = self.manifests / f"{DIGESTS[version]}.json"
        path.write_text(json.dumps({"name": PACKAGE, "version": version, **fields}), encoding="utf-8")

    def test_adds_source_and_version_specific_localizations_without_changing_other_index_fields(self):
        self.capture("1.0.0", localizations={"ja-JP": {"displayName": "旧版ツール"}})
        self.capture("2.0.0", localizations={"zh-CN": {"description": "实用工具。"}})
        source = {
            "description": "Browse the packages.",
            "localizations": {"zh-Hant-TW": {"name": "套件目錄"}},
        }
        index = official_index()
        apply_localizations(index, source, self.manifests)

        expected = official_index()
        expected.update(source)
        versions = expected["packages"][PACKAGE]["versions"]
        versions["1.0.0"]["localizations"] = {"ja-JP": {"displayName": "旧版ツール"}}
        versions["2.0.0"]["localizations"] = {"zh-CN": {"description": "实用工具。"}}
        self.assertEqual(index, expected)

    def test_omits_unprovided_localizations(self):
        self.capture("1.0.0")
        self.capture("2.0.0", localizations={})
        index = official_index()
        index["description"] = "Old listing description."
        index["localizations"] = {"en-US": {"name": "Old listing title"}}
        index["packages"][PACKAGE]["versions"]["1.0.0"]["localizations"] = {
            "en-US": {"displayName": "Old package name"},
        }
        apply_localizations(index, {}, self.manifests)
        self.assertEqual(index, official_index())

    def test_validates_full_language_tags_and_field_shapes(self):
        for tag in ("en-US", "zh-Hant-TW", "es-419", "sl-IT-rozaj", "en-US-u-ca-gregory"):
            with self.subTest(tag=tag):
                localizations = {tag: {"name": "Example"}}
                self.assertEqual(validate_localizations(
                    {"localizations": localizations}, "source.json", LISTING_FIELDS,
                ), localizations)
        for tag in ("en", "zh-Hant", "en_US", "zh--CN", "fr-FR-FR", "sl-IT-rozaj-rozaj", "en-US-u-co-u-cal"):
            with self.subTest(tag=tag):
                with self.assertRaisesRegex(ValueError, "containing language and region"):
                    validate_localizations({"localizations": {tag: {"name": "Example"}}}, "source.json", LISTING_FIELDS)
        for fields, expected in (
            ({"name": "Wrong key"}, "unsupported"),
            ({"description": "  "}, "nonblank"),
            ({"description": 5}, "nonblank"),
            ({}, "at least one"),
            (None, "JSON object"),
        ):
            with self.subTest(fields=fields):
                with self.assertRaisesRegex(ValueError, expected):
                    validate_localizations({"localizations": {"en-US": fields}}, "package.json", PACKAGE_FIELDS)

    def test_reports_repeated_json_member_even_before_case_normalization(self):
        source = self.directory / "source.json"
        source.write_text('{"localizations":{"en-US":{"name":"One"},"en-US":{"name":"Two"}}}', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, r"source\.json\.localizations\.en-US is duplicated"):
            validate_localizations(read_object(source), "source.json", LISTING_FIELDS)
        with self.assertRaisesRegex(ValueError, r"source\.json\.localizations\.en-us duplicates en-US"):
            validate_localizations(
                {"localizations": {"en-US": {"name": "One"}, "en-us": {"description": "Two"}}},
                "source.json", LISTING_FIELDS,
            )

    def test_requires_the_version_of_the_authoritative_zip_manifest(self):
        self.capture("2.0.0")
        with self.assertRaisesRegex(ValueError, f"Missing captured ZIP manifest for {PACKAGE}@1.0.0"):
            apply_localizations(official_index(), {}, self.manifests)
        (self.manifests / f"{DIGESTS['1.0.0']}.json").write_text(
            json.dumps({"name": PACKAGE, "version": "2.0.0"}), encoding="utf-8",
        )
        with self.assertRaisesRegex(ValueError, f"Captured ZIP manifest mismatch for {PACKAGE}@1.0.0"):
            apply_localizations(official_index(), {}, self.manifests)

    def test_cli_reports_package_context_without_writing_a_partial_index(self):
        self.capture("1.0.0", localizations={"ja-JP": {"displayName": "旧版ツール"}})
        self.capture("2.0.0", localizations={"en": {"description": "No region."}})
        source = self.directory / "source.json"
        source.write_text('{"description":"Browse packages."}', encoding="utf-8")
        original = json.dumps(official_index(), indent=4).encode()
        target = self.directory / "index.json"
        target.write_bytes(original)
        result = subprocess.run([
            sys.executable, "-B", "tools/localize_vpm_index.py",
            "--source", str(source), "--index", str(target), "--manifests", str(self.manifests),
        ], encoding="utf-8", capture_output=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn(PACKAGE + "@2.0.0", result.stderr)
        self.assertIn(".localizations.en must use a valid BCP 47 tag", result.stderr)
        self.assertEqual(target.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
