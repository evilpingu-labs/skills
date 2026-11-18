"""Prüft die Anker eines Review-Entwurfs und schreibt das sendefertige JSON.

Jeder Kommentar im Entwurf trägt zusätzlich `expect`: einen Text, der in der
ersten kommentierten Zeile (`start_line`, sonst `line`) stehen muss. Die Dateien
werden aus dem Commit `commit_id` des Entwurfs gelesen, entweder per
`git show` aus einem lokalen Klon (--repo) oder aus einem entpackten Ordner (--src).

Aufruf:
    python pruefe_anker.py entwurf.json review.json --repo E:/git/projekt
    python pruefe_anker.py entwurf.json review.json --src C:/tmp/pr57src

Exit-Code 0: alle Anker stimmen, review.json ist geschrieben.
Exit-Code 1: mindestens ein Anker stimmt nicht, nichts geschrieben.
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path


def lade_datei(pfad, commit, repo, src):
    if src:
        return (Path(src) / pfad).read_text(encoding="utf-8").splitlines()
    ergebnis = subprocess.run(
        ["git", "-C", repo, "show", f"{commit}:{pfad}"],
        capture_output=True,
    )
    if ergebnis.returncode != 0:
        raise FileNotFoundError(ergebnis.stderr.decode("utf-8", "replace").strip())
    return ergebnis.stdout.decode("utf-8").splitlines()


def pruefe(entwurf, repo, src):
    fehler = []
    cache = {}
    commit = entwurf.get("commit_id", "")
    for nr, kommentar in enumerate(entwurf.get("comments", []), start=1):
        pfad = kommentar["path"]
        erste = kommentar.get("start_line", kommentar["line"])
        erwartet = kommentar.pop("expect", None)
        if erwartet is None:
            fehler.append(f"#{nr} {pfad}:{erste}: kein 'expect' angegeben")
            continue
        if kommentar.get("start_line") and kommentar["start_line"] >= kommentar["line"]:
            fehler.append(f"#{nr} {pfad}: start_line muss kleiner als line sein")
            continue
        try:
            if pfad not in cache:
                cache[pfad] = lade_datei(pfad, commit, repo, src)
        except (FileNotFoundError, OSError) as e:
            fehler.append(f"#{nr} {pfad}: Datei nicht lesbar ({e})")
            continue
        zeilen = cache[pfad]
        if kommentar["line"] > len(zeilen):
            fehler.append(f"#{nr} {pfad}:{kommentar['line']}: Datei hat nur {len(zeilen)} Zeilen")
        elif erwartet not in zeilen[erste - 1]:
            fehler.append(f"#{nr} {pfad}:{erste}: erwartet {erwartet!r}, gefunden {zeilen[erste - 1].strip()!r}")
    return fehler


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("entwurf")
    parser.add_argument("ausgabe")
    quelle = parser.add_mutually_exclusive_group(required=True)
    quelle.add_argument("--repo", help="lokaler Klon, der den Commit enthält")
    quelle.add_argument("--src", help="Ordner mit den Dateien auf dem Stand des Commits")
    args = parser.parse_args()

    entwurf = json.loads(Path(args.entwurf).read_text(encoding="utf-8"))
    if args.repo and not entwurf.get("commit_id"):
        print("commit_id fehlt im Entwurf")
        return 1

    fehler = pruefe(entwurf, args.repo, args.src)
    if fehler:
        print("\n".join(fehler))
        return 1

    Path(args.ausgabe).write_text(json.dumps(entwurf, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{len(entwurf.get('comments', []))} Kommentare geprüft, geschrieben nach {args.ausgabe}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
