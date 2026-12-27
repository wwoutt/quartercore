// Divides a widget into equal rows of buttons or tiles, without empty space left over
// Author: wwoutt (2026-12-27), written by Claude (Anthropic)
// License: GPL-3.0 or later
//
// The children place themselves: x: grid.cellX(index), y: grid.cellY(index),
// width: grid.cellWidth(index), height: grid.cellHeight. A last row with fewer
// children gets wider ones.

import QtQuick

Item {
    property int count: 0
    property int wantedColumns: 0           // 0: whatever suits the shape of the widget
    property real aspect: 1.8               // the shape to aim for, width / height
    property real spacing: 8
    property real unit: 10                  // the text size of the widget (EdgeCard.unit)

    readonly property int columns: wantedColumns > 0 ? Math.min(Math.max(1, count), wantedColumns)
        : Math.max(1, Math.min(count, Math.round(Math.sqrt(count * width / Math.max(1, height) / aspect))))
    readonly property int rowCount: Math.max(1, Math.ceil(count / columns))
    readonly property real cellHeight: Math.max(0, (height - spacing * (rowCount - 1)) / rowCount)

    function inRow(index) {
        return Math.max(1, Math.min(columns, count - Math.floor(index / columns) * columns))
    }
    function cellWidth(index) { return Math.max(0, (width - spacing * (inRow(index) - 1)) / inRow(index)) }
    function cellX(index) { return (index % columns) * (cellWidth(index) + spacing) }
    function cellY(index) { return Math.floor(index / columns) * (cellHeight + spacing) }
    // The text grows with the cells, equal in every cell; "lines" is the height the contents need
    function textUnit(lines) {
        const cell = (width - spacing * (columns - 1)) / columns
        return Math.max(10, Math.min(cellHeight / lines, Math.max(unit, cell / 12)))
    }
}
