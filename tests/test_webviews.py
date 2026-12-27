# Tests for a computer without QtWebEngine: the window must still open
# Author: wwoutt (2026-12-27), written by Claude (Anthropic)
# License: GPL-3.0 or later

import json
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


def run(script, *args):
    out = subprocess.run([sys.executable, str(HERE / script), *args], capture_output=True, text=True, timeout=60)
    lines = [line for line in out.stdout.splitlines() if line.startswith("{")]
    return json.loads(lines[-1]) if lines else out.stderr[-2000:]


class WithoutWebEngineTest(unittest.TestCase):
    def test_widgets_with_a_web_view(self):
        self.assertEqual(run("webviews_check.py"), {
            "started": False,
            "CustomWidget": ["WebEngineProfile", "WebEngineView"],
            "WebPageWidget": ["WebEngineProfile", "WebEngineView"]})

    def test_the_window_opens(self):
        result = run("qml_drag_check.py", "--no-web-engine")
        self.assertIsInstance(result, dict, result)
        self.assertEqual(result["selected"], "widget:1")


if __name__ == "__main__":
    unittest.main()
