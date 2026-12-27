# Translations without compiled .qm files
# Author: wwoutt (2026-11-10), written by Claude (Anthropic)
# License: GPL-3.0 or later
#
# The interface is written in English (qsTr in QML, tr in Python). Each
# translation is a JSON file in i18n/ mapping the English text to the
# translated text, so it can be edited without Qt's lrelease tool.
# To add a language: copy i18n/nl.json to i18n/<code>.json and add it to
# LANGUAGES.
# Modified by wwoutt, 2026-12-27: Qt looks the texts up (a .qm made in memory), German and French

import json
import struct
import tempfile
from pathlib import Path

from PySide6.QtCore import QLocale, QTranslator

DIR = Path(__file__).resolve().parent / "i18n"
LANGUAGES = {"en": "English", "nl": "Nederlands", "de": "Deutsch", "fr": "Français"}


def resolve(language):
    """The language code to use for a setting ("system", "en", "nl", ...)."""
    if language in LANGUAGES:
        return language
    system = QLocale.system().name().split("_")[0]
    return system if system in LANGUAGES else "en"


def load(code):
    path = DIR / (code + ".json")
    if code == "en" or not path.exists():
        return {}
    with open(path, encoding="utf-8") as f:
        return {k: v for k, v in json.load(f).items() if not k.startswith("_")}


MAGIC = bytes.fromhex("3cb86418caef9c95cd211cbf60a1bddd")
HASHES, MESSAGES = 0x42, 0x69                   # sections of a .qm file
END, TRANSLATION, SOURCE = 1, 3, 6              # parts of a message


def elf_hash(data):
    """The hash QTranslator looks texts up with."""
    h = 0
    for byte in data:
        h = ((h << 4) + byte) & 0xffffffff
        g = h & 0xf0000000
        if g:
            h ^= g >> 24
        h &= ~g
    return h or 1


def compiled(texts):
    """The texts in Qt's .qm format, without contexts, so a text has one translation everywhere."""
    messages, hashes = bytearray(), []
    for source, translation in texts.items():
        source, translation = source.encode("utf-8"), translation.encode("utf-16-be")
        hashes.append((elf_hash(source), len(messages)))
        messages += struct.pack(">BI", TRANSLATION, len(translation)) + translation
        messages += struct.pack(">BI", SOURCE, len(source)) + source + bytes([END])
    table = b"".join(struct.pack(">II", *entry) for entry in sorted(hashes))
    return MAGIC + b"".join(struct.pack(">BI", tag, len(data)) + data
                            for tag, data in ((HASHES, table), (MESSAGES, bytes(messages))))


class JsonTranslator(QTranslator):
    """Qt itself looks the texts up. A translate() in Python froze the window: Qt's QML loader calls it from
    its own thread, which then waits for Python while Python waits for the loader."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._texts = {}

    @property
    def texts(self):
        return self._texts

    @texts.setter
    def texts(self, texts):
        self._texts = texts
        with tempfile.NamedTemporaryFile(suffix=".qm") as f:
            # Without texts (English) the file isn't valid and the translator is empty, as it should be
            f.write(compiled(texts) if texts else b"")
            f.flush()
            self.load(f.name)

    def set_language(self, code):
        self.texts = load(code)
