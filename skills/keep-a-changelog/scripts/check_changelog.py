#!/usr/bin/env python3
"""Prüft CHANGELOG.md gegen Keep a Changelog 1.1 und das Teilformat des CASOON-Pages-Themes.

Aufruf: check_changelog.py [CHANGELOG.md] [--release x.y.z] [--require-area]
ERROR = Format bricht Theme oder Keep a Changelog, WARN = Empfehlung. Exit 1 bei ERROR.
"""

import argparse
import re
import sys
from datetime import date

KINDS = ["Breaking", "Added", "Changed", "Deprecated", "Removed", "Fixed", "Security"]
RELEASE = re.compile(r"^## \[(?P<version>[^\]]+)\](?: - (?P<date>\S+))?\s*$")
SEMVER = re.compile(r"^\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?$")
AREA = re.compile(r"^\*\*[^*]+:\*\* ")
LONG_ENTRY = 400  # Zeichen; länger ist meist Spezifikation statt Changelog


def semver_key(version):
    core = version.split("-", 1)[0]
    return tuple(int(part) for part in core.split("."))


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("path", nargs="?", default="CHANGELOG.md")
    parser.add_argument("--release", help="erwartete oberste Version")
    parser.add_argument("--require-area", action="store_true", help="fehlender Bereich ist ein Fehler")
    options = parser.parse_args(argv)
    path, release, require_area = options.path, options.release, options.require_area

    errors, warnings = [], []
    lines = open(path, encoding="utf-8").read().split("\n")

    def error(number, message):
        errors.append(f"ERROR {path}:{number}: {message}")

    def warn(number, message):
        warnings.append(f"WARN  {path}:{number}: {message}")

    if not lines or lines[0].strip() != "# Changelog":
        error(1, "erste Zeile muss '# Changelog' sein")

    versions = []  # (Zeile, Version, Datum)
    kind_order = []
    entry, entry_line, kind = None, 0, None
    in_release = False
    unreleased_seen = False

    def close_entry():
        nonlocal entry
        if entry is None:
            return
        if not AREA.match(entry):
            (error if require_area else warn)(entry_line, "Eintrag ohne fetten Bereich '**Bereich:** '")
        if len(entry) > LONG_ENTRY:
            warn(entry_line, f"Eintrag mit {len(entry)} Zeichen — Details in die Doku verlinken")
        entry = None

    for number, line in enumerate(lines, 1):
        if line.startswith("## "):
            close_entry()
            match = RELEASE.match(line)
            if not match:
                error(number, f"Release-Überschrift nicht im Format '## [x.y.z] - YYYY-MM-DD': {line!r}")
                continue
            version, day = match["version"], match["date"]
            in_release, kind, kind_order = True, None, []
            if version == "Unreleased":
                if versions or unreleased_seen:
                    error(number, "[Unreleased] muss die oberste Release-Überschrift sein")
                unreleased_seen = True
                if day:
                    error(number, "[Unreleased] hat kein Datum")
                continue
            if version.startswith("v"):
                error(number, "Version ohne 'v' schreiben")
            if not SEMVER.match(version.lstrip("v")):
                error(number, f"keine SemVer-Version: {version}")
            if not day:
                error(number, f"Version {version} ohne Datum")
            else:
                try:
                    date.fromisoformat(day)
                except ValueError:
                    error(number, f"Datum nicht ISO YYYY-MM-DD: {day}")
            versions.append((number, version, day))
        elif line.startswith("#### "):
            close_entry()
            error(number, "'####' erscheint auf der Projektseite nicht — Bereich fett in den Eintrag")
        elif line.startswith("### "):
            close_entry()
            name = line[4:].strip()
            if not in_release:
                error(number, "'###' vor der ersten Release-Überschrift")
            if name not in KINDS:
                error(number, f"unbekannte Art {name!r}; erlaubt: {', '.join(KINDS)}")
            else:
                if name in kind_order:
                    error(number, f"Art {name} doppelt in diesem Release")
                elif kind_order and KINDS.index(name) < KINDS.index(kind_order[-1]):
                    warn(number, f"Art {name} vor {kind_order[-1]} einordnen")
                kind_order.append(name)
            kind = name
        elif re.match(r"^\s*[-*] ", line):
            close_entry()
            if line.startswith((" ", "\t")):
                error(number, "verschachtelte Liste — wird auf der Projektseite flach")
            if kind is None and in_release:
                error(number, "Eintrag ohne '### <Art>' darüber")
            entry, entry_line = line.split(" ", 1)[1].strip(), number
        elif entry is not None and line.strip():
            entry += " " + line.strip()
        else:
            close_entry()
    close_entry()

    if not unreleased_seen:
        warn(1, "'## [Unreleased]' fehlt")
    for (_, newer, newer_day), (number, older, older_day) in zip(versions, versions[1:]):
        try:
            if semver_key(newer.lstrip("v")) <= semver_key(older.lstrip("v")):
                error(number, f"Reihenfolge: {older} steht unter {newer}, muss älter sein")
        except ValueError:
            pass
        if newer_day and older_day and newer_day < older_day:
            error(number, f"Datum von {older} ({older_day}) liegt nach {newer} ({newer_day})")
    if release:
        if not versions or versions[0][1] != release:
            error(1, f"--release {release}: oberste Version ist {versions[0][1] if versions else 'keine'}")

    for message in errors + warnings:
        print(message)
    print(f"{len(versions)} Versionen, {len(errors)} Fehler, {len(warnings)} Hinweise")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
