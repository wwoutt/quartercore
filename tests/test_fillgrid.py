# Tests for the grid that divides a widget into buttons (qml/edge/FillGrid.qml)
# Author: wwoutt (2026-12-27), written by Claude (Anthropic)
# License: GPL-3.0 or later

import os
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QCoreApplication, QUrl  # noqa: E402
from PySide6.QtQml import QQmlComponent, QQmlEngine, QQmlExpression  # noqa: E402

EDGE = ROOT / "quartercore" / "qml" / "edge"


class FillGridTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QCoreApplication.instance() or QCoreApplication([])
        cls.engine = QQmlEngine()

    def cells(self, **properties):
        component = QQmlComponent(self.engine, QUrl.fromLocalFile(str(EDGE / "FillGrid.qml")))
        grid = component.createWithInitialProperties(properties)
        self.assertIsNotNone(grid, component.errorString())

        def value(code):
            return QQmlExpression(self.engine.contextForObject(grid) or self.engine.rootContext(), grid, code).evaluate()[0]
        found = [tuple(float(value(f"{part}({i})")) for part in ("cellX", "cellY", "cellWidth")) + (float(value("cellHeight")),)
                 for i in range(properties["count"])]
        self.unit = float(value("textUnit(2)"))
        return found

    def test_no_space_is_left(self):
        for width, height in ((700, 200), (700, 420), (200, 700), (90, 40)):
            for count in range(1, 9):
                for wanted in (0, 1, 2, 3, 12):
                    with self.subTest(width=width, height=height, count=count, wanted=wanted):
                        cells = self.cells(width=width, height=height, count=count, wantedColumns=wanted, spacing=0)
                        self.assertAlmostEqual(sum(w * h for _, _, w, h in cells), width * height, delta=1)
                        for x, y, w, h in cells:
                            self.assertTrue(x >= 0 and y >= 0 and x + w <= width + 0.01 and y + h <= height + 0.01)

    def test_a_short_last_row_gets_wider(self):
        cells = self.cells(width=208, height=108, count=3, wantedColumns=2, spacing=8)
        self.assertEqual(cells, [(0, 0, 100, 50), (108, 0, 100, 50), (0, 58, 208, 50)])

    def test_text_grows_with_the_cells(self):
        self.cells(width=480, height=400, count=1, unit=12)
        self.assertEqual(self.unit, 40)
        self.cells(width=480, height=40, count=1, unit=12)      # low: limited by the height
        self.assertEqual(self.unit, 20)

    def test_nothing_to_show(self):
        self.assertEqual(self.cells(width=100, height=100, count=0), [])

    def test_no_widget_limits_its_buttons(self):
        for path in EDGE.glob("*Widget.qml"):
            self.assertIsNone(re.search(r"height: Math\.min\([^\n]*grid\.rowCount", path.read_text()), path.name)


if __name__ == "__main__":
    unittest.main()
