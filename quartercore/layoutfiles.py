# Layouts as files: automatic backups, export, sharing and import
# Author: wwoutt (2026-12-27), written by Claude (Anthropic)
# License: GPL-3.0 or later
#
# Before a layout is saved, the old one goes to ~/.config/Quartercore/backups
# (the newest 10 are kept). An export for yourself holds everything, also
# passwords; one to share only holds places, colours, numbers and choices.
# A file from someone else can hold commands (shortcut buttons) and addresses,
# so those are only taken over when the user says the file is their own.

import copy
import json
import os
from datetime import datetime
from pathlib import Path

from . import edgelayout as store
from .edge import widget_settings

KEEP = 10
MAX_SIZE = 5_000_000
# What says nothing about the user or their devices
SAFE_KINDS = ("color", "int", "float", "bool", "choice")
PLACE = ("latitude", "longitude")       # numbers, but they say where the user lives


def backup_folder(path):
    return Path(path).parent / "backups"


def make_backup(path, now=None):
    """Copies the layout file to the backups, unless the newest backup is the same."""
    try:
        data = Path(path).read_bytes()
    except OSError:
        return None
    folder = backup_folder(path)
    known = sorted(folder.glob("xeneon-edge-*.json"))
    if known and known[-1].read_bytes() == data:
        return known[-1]
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / (now or datetime.now()).strftime("xeneon-edge-%Y%m%d-%H%M%S.json")
    write_private(target, data)
    for old in sorted(folder.glob("xeneon-edge-*.json"))[:-KEEP]:
        old.unlink(missing_ok=True)
    return target


def backups(path):
    """[{"file", "time", "widgets"}], newest first."""
    out = []
    for file in sorted(backup_folder(path).glob("xeneon-edge-*.json"), reverse=True):
        layout = store.load(file)
        try:
            when = datetime.strptime(file.stem, "xeneon-edge-%Y%m%d-%H%M%S")
        except ValueError:
            continue
        if layout is not None:
            out.append({"file": file.name, "time": when.strftime("%d-%m-%Y %H:%M:%S"),
                        "widgets": len(layout["items"])})
    return out


def load_backup(path, name):
    if name not in {b["file"] for b in backups(path)}:
        return None
    return store.load(backup_folder(path) / name)


def write_private(path, data):
    temporary = Path(str(path) + ".tmp")
    temporary.unlink(missing_ok=True)
    with open(os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as f:
        f.write(data)
    temporary.replace(path)


def looks_only(layout):
    """A copy with only places, colours, numbers and choices; the rest gets its default."""
    out = copy.deepcopy(layout)
    for item in out["items"]:
        if item.get("custom"):
            continue        # own widgets keep their settings elsewhere, they aren't in this file
        safe = widget_settings(item["widgetId"])
        for field in store.fields(safe["template"]):
            name = field["name"]
            if field["kind"] in SAFE_KINDS and not field.get("secret") and name not in PLACE \
                    and name in item["settings"]:
                safe[name] = item["settings"][name]
        item["settings"] = safe
    return out


def personal(layout):
    """Whether the layout holds more than looks: texts, addresses, commands, devices."""
    return [i["settings"] for i in looks_only(layout)["items"]] != [i["settings"] for i in layout["items"]]


def export(layout, path, share):
    data = looks_only(layout) if share else layout
    write_private(Path(path), (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode())


def read_file(path):
    """The layout in a file the user picked, or None. Items with settings the editor refuses get defaults."""
    try:
        if os.path.getsize(path) > MAX_SIZE:
            return None
        layout = store.load(path)
    except OSError:
        return None
    if layout is None or not layout["items"]:
        return None
    placed = []
    for item in layout["items"]:
        if not item.get("custom") and store.check_settings(item["settings"]):
            item["settings"] = widget_settings(item["widgetId"])
        if not item["hidden"] and not store.fits(item, placed, store.grid_of(layout)):
            item["hidden"] = True
        placed.append(item)
    return layout
