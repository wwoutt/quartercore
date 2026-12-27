# Tests for the window with all widgets: their groups and descriptions, and the window itself
# Author: wwoutt (2026-12-27), written by Claude (Anthropic)
# License: GPL-3.0 or later

import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from quartercore import widgetcatalog  # noqa: E402
from quartercore.edge import WIDGET_DEFAULTS  # noqa: E402
from quartercore.edgeeditor import WIDGET_NAMES  # noqa: E402


class CatalogTest(unittest.TestCase):
    def test_every_widget_has_a_group_and_a_description(self):
        self.assertEqual(set(widgetcatalog.WIDGETS), set(WIDGET_DEFAULTS))
        self.assertEqual(set(WIDGET_NAMES), set(WIDGET_DEFAULTS))
        groups = {value for value, _ in widgetcatalog.CATEGORIES}
        self.assertEqual({category for category, _ in widgetcatalog.WIDGETS.values()}, groups)
        self.assertTrue(all(description for _, description in widgetcatalog.WIDGETS.values()))

    def test_window(self):
        result = subprocess.run([sys.executable, str(ROOT / "tests" / "widgetbrowser_check.py")],
                                capture_output=True, text=True, timeout=90, env=dict(os.environ))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("ok", result.stdout)


if __name__ == "__main__":
    unittest.main()
