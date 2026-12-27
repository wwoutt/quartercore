# Tests for picking the look: the window must open on a desktop without KDE
# Author: wwoutt (2026-12-27), written by Claude (Anthropic)
# License: GPL-3.0 or later

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from quartercore import style  # noqa: E402


class StyleTest(unittest.TestCase):
    def test_kde_only_when_installed(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(style.pick([folder]), "Fusion")
            self.assertEqual(style.pick([]), "Fusion")
            module = Path(folder) / "org" / "kde" / "desktop"
            module.mkdir(parents=True)
            (module / "qmldir").write_text("module org.kde.desktop")
            self.assertEqual(style.pick(["/nonexistent", folder]), "org.kde.desktop")

    def test_folders(self):
        folders = style.import_folders({"QML_IMPORT_PATH": "/a:/b"})
        self.assertEqual(folders[:2], ["/a", "/b"])
        self.assertTrue(folders[-1])


if __name__ == "__main__":
    unittest.main()
