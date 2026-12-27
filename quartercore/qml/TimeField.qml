// A field for a time of day (HH:MM); a wrong time goes back to the old one
// Author: wwoutt (2026-12-27), written by Claude (Anthropic)
// License: GPL-3.0 or later

import QtQuick
import QtQuick.Controls

TextField {
    id: field
    property string value
    signal picked(string value)

    implicitWidth: 74
    horizontalAlignment: Text.AlignHCenter
    placeholderText: "00:00"
    text: value
    onValueChanged: text = value
    onEditingFinished: {
        const parts = text.trim().match(/^(\d{1,2})[:.](\d{2})$/)
        const time = parts && Number(parts[1]) < 24 && Number(parts[2]) < 60 ? ("0" + parts[1]).slice(-2) + ":" + parts[2] : ""
        if (time !== "" && time !== value) picked(time)
        text = Qt.binding(() => field.value)
    }
}
