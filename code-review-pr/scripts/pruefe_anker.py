"""Prüft die Anker eines Review-Entwurfs und schreibt das sendefertige JSON.

Jeder Kommentar im Entwurf trägt zusätzlich `expect`: einen Text, der in der
ersten kommentierten Zeile (`start_line`, sonst `line`) stehen muss. Die Dateien
werden aus dem geprüften Commit gelesen, entweder per `git show` aus einem
lokalen Klon (--repo) oder aus einem entpackten Ordner (--src).

GitHub (Standard): Der Commit ist `commit_id`. Die Ausgabe ist eine Datei mit
dem Review für `POST repos/<o>/<r>/pulls/<nr>/reviews`.

GitLab (--gitlab): Der Entwurf trägt statt `commit_id` die `diff_refs` der MR
(base_sha, start_sha, head_sha), geprüft wird auf head_sha. Die Ausgabe ist ein
leerer oder neuer Ordner mit einer Datei je Draft Note (`00.json`, `01.json` …,
zuerst der Text des Reviews) für `POST projects/<p>/merge_requests/<iid>/draft_notes`.
Dabei
- setzt das Skript die `position` mit `new_line` und, bei unveränderten Zeilen,
  `old_line` aus dem Diff der MR,
- schreibt es ```suggestion in ```suggestion:-N+0 um, damit wie bei GitHub die
  Zeilen start_line bis line ersetzt werden (der Kommentar hängt an `line`),
- prüft es, dass alle Zeilen von start_line bis line im Diff liegen.
Den Diff liest es aus --diff (JSON von `.../merge_requests/<iid>/diffs` oder ein
Unified Diff), sonst mit --repo per `git diff base_sha head_sha`.

Aufruf:
    python pruefe_anker.py entwurf.json review.json --repo E:/git/projekt
    python pruefe_anker.py entwurf.json review.json --src C:/tmp/pr57src
    python pruefe_anker.py entwurf.json notes/ --gitlab --repo E:/git/projekt
    python pruefe_anker.py entwurf.json notes/ --gitlab --src C:/tmp/mr12src --diff diffs.json

Exit-Code 0: alle Anker stimmen, Ausgabe ist geschrieben.
Exit-Code 1: mindestens ein Anker stimmt nicht, nichts geschrieben.
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

HUNK = re.compile(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")
SUGGESTION = re.compile(r"^(`{3,})suggestion[ \t]*$", re.MULTILINE)


def git(repo, *argumente):
    ergebnis = subprocess.run(
        ["git", "-C", repo, "-c", "core.quotepath=false", *argumente],
        capture_output=True,
    )
    if ergebnis.returncode != 0:
        raise FileNotFoundError(ergebnis.stderr.decode("utf-8", "replace").strip())
    return ergebnis.stdout.decode("utf-8")


def lade_datei(pfad, commit, repo, src):
    if src:
        return (Path(src) / pfad).read_text(encoding="utf-8").splitlines()
    return git(repo, "show", f"{commit}:{pfad}").splitlines()


def pruefe(entwurf, commit, repo, src):
    fehler = []
    cache = {}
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


def kopfpfad(text, praefix):
    text = text.rstrip("\t")
    if text == "/dev/null":
        return None
    if len(text) > 1 and text[0] == '"' and text[-1] == '"':
        text = text[1:-1]
    return text[len(praefix):] if text.startswith(praefix) else text


def lies_unified_diff(text):
    """Liefert {neuer_pfad: {"old_path": …, "zeilen": {neue_zeile: alte_zeile oder None}}}.

    None heißt: Zeile ist neu. Gelöschte Dateien tauchen nicht auf.
    """
    dateien = {}
    zeilen = {}
    alt_pfad = None
    alt = neu = rest_alt = rest_neu = 0
    for z in text.splitlines():
        if rest_alt > 0 or rest_neu > 0:
            if z.startswith("\\"):
                continue
            if z.startswith("+"):
                zeilen[neu] = None
                neu += 1
                rest_neu -= 1
            elif z.startswith("-"):
                alt += 1
                rest_alt -= 1
            else:
                zeilen[neu] = alt
                alt += 1
                neu += 1
                rest_alt -= 1
                rest_neu -= 1
            continue
        if z.startswith("--- "):
            alt_pfad = kopfpfad(z[4:], "a/")
        elif z.startswith("+++ "):
            neu_pfad = kopfpfad(z[4:], "b/")
            if neu_pfad is None:
                zeilen = {}
            else:
                eintrag = dateien.setdefault(neu_pfad, {"old_path": alt_pfad or neu_pfad, "zeilen": {}})
                zeilen = eintrag["zeilen"]
        else:
            m = HUNK.match(z)
            if m:
                alt, rest_alt = int(m[1]), int(m[2]) if m[2] is not None else 1
                neu, rest_neu = int(m[3]), int(m[4]) if m[4] is not None else 1
    return dateien


def lies_json_folge(text):
    """Liest ein oder mehrere JSON-Werte hintereinander, wie `--paginate` sie ausgibt."""
    decoder = json.JSONDecoder()
    werte = []
    pos = 0
    text = text.strip()
    while pos < len(text):
        wert, pos = decoder.raw_decode(text, pos)
        werte.append(wert)
        while pos < len(text) and text[pos].isspace():
            pos += 1
    return werte


def diff_aus_api(text):
    """Baut aus der Antwort von `.../diffs` (oder dem älteren `.../changes`) einen Unified Diff."""
    eintraege = []
    for wert in lies_json_folge(text):
        if isinstance(wert, dict):
            wert = wert.get("changes", [])
        eintraege.extend(wert)
    teile = []
    for e in eintraege:
        alt = "/dev/null" if e.get("new_file") else f"a/{e['old_path']}"
        neu = "/dev/null" if e.get("deleted_file") else f"b/{e['new_path']}"
        teile.append(f"--- {alt}\n+++ {neu}\n{e.get('diff', '')}")
    return "\n".join(teile)


def lade_diff(args, refs):
    if args.diff:
        text = Path(args.diff).read_text(encoding="utf-8")
        if text.lstrip()[:1] in ("[", "{"):
            text = diff_aus_api(text)
    else:
        text = git(args.repo, "diff", "-M", "--no-color", "--no-ext-diff", refs["base_sha"], refs["head_sha"])
    return lies_unified_diff(text)


def baue_gitlab(entwurf, diff):
    refs = entwurf["diff_refs"]
    notes = []
    fehler = []
    if entwurf.get("body"):
        notes.append({"note": entwurf["body"]})
    for nr, kommentar in enumerate(entwurf.get("comments", []), start=1):
        pfad = kommentar["path"]
        letzte = kommentar["line"]
        erste = kommentar.get("start_line", letzte)
        if "LEFT" in (kommentar.get("side"), kommentar.get("start_side")):
            fehler.append(f"#{nr} {pfad}:{letzte}: Kommentare an gelöschten Zeilen gehen hier nicht, an eine Zeile im neuen Stand hängen")
            continue
        datei = diff.get(pfad)
        if datei is None:
            fehler.append(f"#{nr} {pfad}: Datei nicht im Diff der MR")
            continue
        fehlend = [z for z in range(erste, letzte + 1) if z not in datei["zeilen"]]
        if fehlend:
            fehler.append(f"#{nr} {pfad}: Zeile(n) {', '.join(map(str, fehlend))} nicht im Diff der MR")
            continue
        position = {
            "position_type": "text",
            "base_sha": refs["base_sha"],
            "start_sha": refs["start_sha"],
            "head_sha": refs["head_sha"],
            "old_path": datei["old_path"],
            "new_path": pfad,
            "new_line": letzte,
        }
        if datei["zeilen"][letzte] is not None:
            position["old_line"] = datei["zeilen"][letzte]
        body = SUGGESTION.sub(lambda m: f"{m[1]}suggestion:-{letzte - erste}+0", kommentar["body"])
        notes.append({"note": body, "position": position})
    return notes, fehler


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("entwurf")
    parser.add_argument("ausgabe", help="Datei (GitHub) bzw. leerer oder neuer Ordner (GitLab)")
    quelle = parser.add_mutually_exclusive_group(required=True)
    quelle.add_argument("--repo", help="lokaler Klon, der den Commit enthält")
    quelle.add_argument("--src", help="Ordner mit den Dateien auf dem Stand des Commits")
    parser.add_argument("--gitlab", action="store_true", help="Draft Notes für eine GitLab-MR erzeugen")
    parser.add_argument("--diff", help="GitLab: Diff der MR (JSON von .../diffs oder Unified Diff)")
    args = parser.parse_args()

    entwurf = json.loads(Path(args.entwurf).read_text(encoding="utf-8"))

    if not args.gitlab:
        commit = entwurf.get("commit_id")
        if args.repo and not commit:
            print("commit_id fehlt im Entwurf")
            return 1
        fehler = pruefe(entwurf, commit, args.repo, args.src)
        if fehler:
            print("\n".join(fehler))
            return 1
        Path(args.ausgabe).write_text(json.dumps(entwurf, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"{len(entwurf.get('comments', []))} Kommentare geprüft, geschrieben nach {args.ausgabe}")
        return 0

    refs = entwurf.get("diff_refs") or {}
    fehlende_refs = [k for k in ("base_sha", "start_sha", "head_sha") if not refs.get(k)]
    if fehlende_refs:
        print(f"diff_refs im Entwurf unvollständig, es fehlt: {', '.join(fehlende_refs)}")
        return 1
    if args.src and not args.diff:
        print("Mit --src braucht --gitlab den Diff der MR über --diff")
        return 1
    ordner = Path(args.ausgabe)
    if ordner.exists() and (not ordner.is_dir() or any(ordner.iterdir())):
        print(f"{ordner} muss ein leerer oder noch nicht vorhandener Ordner sein")
        return 1

    fehler = pruefe(entwurf, refs["head_sha"], args.repo, args.src)
    try:
        diff = lade_diff(args, refs)
    except (FileNotFoundError, OSError, ValueError, KeyError) as e:
        print(f"Diff der MR nicht lesbar ({e})")
        return 1
    notes, fehler_gitlab = baue_gitlab(entwurf, diff)
    fehler += fehler_gitlab
    if fehler:
        print("\n".join(fehler))
        return 1

    ordner.mkdir(parents=True, exist_ok=True)
    for i, note in enumerate(notes):
        (ordner / f"{i:02d}.json").write_text(json.dumps(note, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{len(entwurf.get('comments', []))} Kommentare geprüft, {len(notes)} Draft Notes geschrieben nach {ordner}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
