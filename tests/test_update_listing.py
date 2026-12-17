from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools.update_listing import WORKFLOW, update


class ListingUpdateTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.path = self.root / ".github/workflows/build-listing.yml"
        self.path.parent.mkdir(parents=True)
        self.old = "a" * 40
        self.new = "b" * 40
        self.workflow = (
            f"jobs:\r\n  publish:\r\n    uses: '{WORKFLOW}@{self.old}' # reviewed\r\n"
            f"  other:\r\n    uses: example/other/.github/workflows/build.yml@{self.old}\r\n"
        ).encode()
        self.path.write_bytes(self.workflow)

    def test_check_only_and_apply_preserve_other_refs_and_line_endings(self):
        with redirect_stdout(StringIO()) as log:
            update([self.root], self.new)
            self.assertEqual(self.path.read_bytes(), self.workflow)
            update([self.root], self.new, apply=True)
            update([self.root], self.new, apply=True)
        self.assertIn("up to date", log.getvalue())
        self.assertEqual(self.path.read_bytes(), self.workflow.replace(self.old.encode(), self.new.encode(), 1))

    def test_validate_all_callers_before_writing(self):
        with self.assertRaises(ValueError):
            update([self.root, self.root / "missing"], self.new, apply=True)
        self.assertEqual(self.path.read_bytes(), self.workflow)

    def test_reject_ambiguous_pins_and_branch_names(self):
        with self.assertRaises(ValueError):
            update([self.root], "main", apply=True)
        self.path.with_suffix(".yaml").write_bytes(self.workflow)
        with self.assertRaises(ValueError):
            update([self.root], self.new, apply=True)
        self.assertEqual(self.path.read_bytes(), self.workflow)
