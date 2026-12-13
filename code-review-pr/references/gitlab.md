# GitLab: Merge Requests

Ablauf, Bewertung und die Regeln zum Schreiben der Anmerkungen gelten wie in [SKILL.md](../SKILL.md). Hier steht, was bei GitLab anders ist: Befehle, Format zum Posten, Fallstricke und Rechte. „PR“ heißt bei GitLab „Merge Request“ (MR), „Review-Thread“ heißt „Discussion“.

## Adressierung

- Link einer MR: `https://<host>/<gruppe>[/<untergruppe>…]/<projekt>/-/merge_requests/<iid>`. Der Host kann `gitlab.com` oder eine eigene Instanz sein. `<iid>` ist die Nummer der MR im Projekt.
- In der API steht das Projekt als URL-kodierter Pfad, `/` wird `%2F`: `projects/gruppe%2Funtergruppe%2Fprojekt/…`. Im Folgenden ist das `<p>`.
- `glab api` spricht standardmäßig mit dem Host, auf dem `glab` angemeldet ist. Bei einer eigenen Instanz `--hostname <host>` mitgeben.
- `glab` liegt unter Windows oft nicht im `PATH` der Session. Dann den Installationsordner suchen (winget: unter `%LOCALAPPDATA%\Microsoft\WinGet\Packages`, sonst unter `C:\Program Files`) und `glab.exe` mit vollem Pfad aufrufen.
- `glab api` kennt kein `--jq`. Antworten in PowerShell mit `| ConvertFrom-Json` auswerten.

## Schritt 1: MR und Zugriff

- `glab auth status` prüft die Anmeldung, siehe [Anmeldung](#anmeldung).
- `glab api projects/<p>/merge_requests/<iid>` liefert `title`, `state`, `source_branch`, `sha` und `diff_refs` mit `base_sha`, `start_sha` und `head_sha`. `head_sha` ist der Commit, auf den sich alle Zeilennummern beziehen. Die drei `diff_refs` braucht später jede Anmerkung.
- Kommt die MR aus einem Fork, liegt der Code trotzdem im Zielprojekt unter `refs/merge-requests/<iid>/head`.

## Schritt 2: Code auf genau diesem Commit

- Lokaler Klon: `git fetch origin refs/merge-requests/<iid>/head`, dann mit `head_sha` vergleichen und wie bei GitHub mit `git archive` auspacken.
- Ohne Klon: `glab api "projects/<p>/repository/archive.tar.gz?sha=<head_sha>" > mr.tar.gz`, dann `tar -xzf mr.tar.gz -C <ordner> --strip-components=1`. Das Umleiten in Bash oder PowerShell ab 7.4 ausführen, ältere PowerShell zerstört dabei die Binärdaten. Zu Zeilenenden gilt dasselbe wie beim Tarball von GitHub.
- Den Diff der MR für das Anker-Skript holen: `glab api "projects/<p>/merge_requests/<iid>/diffs?per_page=100" --paginate > diffs.json`. Ältere Instanzen (vor GitLab 15.7) kennen nur `…/changes`. Das Skript liest beides. Sehr große Dateien liefert die API ohne Diff, Anmerkungen daran gehen nicht inline.
- `CLAUDE.md`, `AGENTS.md` usw. wie bei GitHub lesen.

## Review posten

GitLab hat kein Review-Objekt wie GitHub. Das Gegenstück sind **Draft Notes**: Entwürfe, die erst beim Veröffentlichen sichtbar werden, alle auf einmal und mit einer Benachrichtigung.

Der Entwurf sieht aus wie bei GitHub, nur mit `diff_refs` statt `commit_id` und ohne `side`:

```json
{
  "diff_refs": {"base_sha": "<…>", "start_sha": "<…>", "head_sha": "<…>"},
  "body": "Kurzer Überblick mit Bewertungstabelle. Vorschläge sind aus dem Code abgeleitet, nicht gebaut.",
  "comments": [
    {"path": "app/src/Foo.kt", "start_line": 10, "line": 12,
     "expect": "fun foo(", "body": "**[Bug · hoch] Titel**\n\nWarum.\n\n```suggestion\n<Ersatz für Zeile 10–12>\n```"}
  ]
}
```

1. **Vorhandene Entwürfe prüfen:** `glab api projects/<p>/merge_requests/<iid>/draft_notes`. Ist die Liste nicht leer, hat der Nutzer eigene, unveröffentlichte Kommentare an der MR. Das Veröffentlichen unten würde sie mit veröffentlichen. Den Nutzer fragen, ob er sie selbst abschickt, verwirft oder mit veröffentlicht haben will, und nichts daran verändern.
2. **Anker prüfen und Draft Notes bauen:**
   `python <Skill>/scripts/pruefe_anker.py <entwurf.json> <ordner> --gitlab --repo <klon>` oder mit `--src <ordner> --diff diffs.json`.
   Das Skript prüft `expect` wie bei GitHub und schreibt je Anmerkung eine Datei in `<ordner>`, zuerst den Text des Reviews. Dabei
   - setzt es die `position` mit den `diff_refs`, `old_path`/`new_path`, `new_line` und bei unveränderten Zeilen auch `old_line`. Fehlt `old_line` an einer unveränderten Zeile, landet der Kommentar ohne Bezug zur Zeile oder GitLab lehnt ihn ab.
   - prüft es, dass alle Zeilen von `start_line` bis `line` im Diff liegen.
   - schreibt es ` ```suggestion` in ` ```suggestion:-N+0` um. Bei GitLab hängt der Kommentar an einer Zeile (`line`), und `-N` nimmt die N Zeilen darüber mit. Ergebnis wie bei GitHub: Ersetzt werden die Zeilen `start_line` bis `line`.
3. **Anlegen**, in PowerShell:
   ```powershell
   Get-ChildItem <ordner>\*.json | Sort-Object Name | ForEach-Object {
     glab api -X POST "projects/<p>/merge_requests/<iid>/draft_notes" -H "Content-Type: application/json" --input $_.FullName
   }
   ```
4. **Veröffentlichen:** `glab api -X POST "projects/<p>/merge_requests/<iid>/draft_notes/bulk_publish"`.
5. **Kontrollieren:** `glab api "projects/<p>/merge_requests/<iid>/discussions?per_page=100"`. Jede Inline-Anmerkung muss als `"type": "DiffNote"` mit `position` dastehen. Steht sie als normaler Kommentar da, hat die Position nicht gepasst. Dann dem Nutzer sagen, welche, und sie korrigieren, nicht doppelt posten.

- **Freigeben** (`glab mr approve`) nur auf ausdrücklichen Wunsch, wie `APPROVE` bei GitHub.
- Kennt die Instanz keine Draft Notes, die Anmerkungen einzeln mit `POST projects/<p>/merge_requests/<iid>/discussions` und demselben Inhalt anlegen. Das erzeugt eine Benachrichtigung je Kommentar, also den Nutzer vorher fragen.

### Fallstricke

- **Vor dem Anlegen** noch einmal prüfen, ob `diff_refs.head_sha` unverändert ist. Hat sich die MR bewegt, die Anker neu prüfen.
- **HTTP 5xx beim Anlegen:** Die Draft Note kann trotzdem angelegt worden sein. Erst `…/draft_notes` abfragen und nur senden, was fehlt.
- **Später korrigieren:** eine veröffentlichte Notiz mit `glab api -X PUT "projects/<p>/merge_requests/<iid>/discussions/<discussion_id>/notes/<note_id>" -F body=@datei.md`. Löschen nur, wenn der Nutzer das sagt. Vorher Autor und Anfang des Texts prüfen.

## Folgerunde

1. Neue `diff_refs` holen wie in Schritt 1. Was sich seit dem letzten geprüften Commit geändert hat, zeigt `glab api "projects/<p>/repository/compare?from=<alt>&to=<head_sha>"`, Feld `diffs` mit `new_path`, `new_file`, `deleted_file`, `renamed_file`. Die Versionen der MR mit ihren `diff_refs` liefert `…/merge_requests/<iid>/versions`.
2. Die bisherigen Threads liefert `glab api "projects/<p>/merge_requests/<iid>/discussions?per_page=100"`: je Discussion `id` und `notes`. Der erste Eintrag in `notes` hat `position`, `resolvable`, `resolved` und `author.username`.
3. Prüfen und posten wie bei GitHub. Die neuen Anmerkungen brauchen die neuen `diff_refs`.
4. **Erledigte Threads schließen**, wenn der Nutzer das möchte: `glab api -X PUT "projects/<p>/merge_requests/<iid>/discussions/<id>?resolved=true"`. Das darf nur, wer mindestens die Rolle *Developer* hat oder die MR verfasst hat. Sonst eine Liste der erledigten Threads geben, damit der Nutzer sie selbst schließt.

## Rote Pipeline

- Pipelines der MR: `glab api projects/<p>/merge_requests/<iid>/pipelines`, die erste ist die neueste. Fehlgeschlagene Jobs: `glab api "projects/<p>/pipelines/<id>/jobs?scope[]=failed"`. Log eines Jobs: `glab api projects/<p>/jobs/<job_id>/trace`. `glab ci view` ist interaktiv und taugt hier nicht.
- Die Konfiguration steht in `.gitlab-ci.yml` und in Dateien, die sie per `include` einbindet. Liegt die Ursache außerhalb des Diffs, die Anmerkung an den fehlschlagenden Job hängen, sofern der im Diff liegt, sonst in den Text des Reviews.

## Anmeldung

- Anmelden lässt sich der Nutzer selbst, mit dem Token in der Zwischenablage, über das Eingabefeld der Session:
  `! powershell.exe -NoProfile -Command "Get-Clipboard | glab auth login --hostname <host> --stdin"`
- Je nach Version speichert `glab` das Token im Klartext in seiner Konfigurationsdatei, nicht im Schlüsselbund. Deshalb am Ende anbieten, sich mit `glab auth logout --hostname <host>` wieder abzumelden. Das Token nie ausgeben und nie in Dateien schreiben.
- Ist `glab` nicht installiert: `winget install --id GLab.GLab`.
- Bei GitLab bestimmen zwei Dinge, was geht: der **Scope** des Tokens und die **Rolle** des Kontos im Projekt.

  | Scope bzw. Rolle | Wofür |
  |---|---|
  | Scope *read_api* | MR, Diffs, Discussions, Archiv, Pipelines und Logs lesen |
  | Scope *read_repository* | `git fetch` über HTTPS mit dem Token |
  | Scope *api* | Kommentare und Draft Notes anlegen, ändern, löschen, Threads schließen, Issues anlegen. Einen engeren Scope zum Schreiben gibt es nicht, *api* erlaubt alles, was die Rolle darf. |
  | Rolle *Reporter* | Kommentare an MRs |
  | Rolle *Developer* oder Autor der MR | Threads schließen. *Developer* darf auch auf ungeschützte Branches pushen. Deshalb nicht darum bitten, sondern dem Nutzer sagen, dass er die Threads sonst selbst über „Resolve thread“ schließt. |

- Dem Nutzer ein Token mit kurzer Laufzeit empfehlen. Am engsten ist ein **Project Access Token**: nur dieses Projekt, Rolle wählbar. Es kann nur anlegen, wer im Projekt *Maintainer* ist, und auf gitlab.com nur in bezahlten Tarifen. Ein Personal Access Token mit *api* gibt Zugriff auf alles, was das Konto darf. Das offen sagen, wenn der Nutzer danach fragt.
- 401 heißt: Token ungültig oder abgelaufen. 403 heißt: Scope oder Rolle fehlt. Dann das Fehlende nennen und nicht mit anderen Wegen herumprobieren.
