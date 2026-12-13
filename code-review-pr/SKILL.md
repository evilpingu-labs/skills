---
name: code-review-pr
description: Code-Review (CR) einer GitHub-Pull-Request oder GitLab-Merge-Request mit Anmerkungen direkt an der PR/MR – inline an den Dateien, mit Änderungsvorschlägen (suggestion), gepostet per gh bzw. glab. Verwenden, wenn der Nutzer ein CR/Review zu einer PR oder MR möchte, eine PR-URL (github.com/<owner>/<repo>/pull/<nr>), eine MR-URL (<host>/<gruppe>/<projekt>/-/merge_requests/<nr>) oder eine PR-/MR-Nummer schickt – auch einen nackten Link ohne weiteren Text –, fragt ob eine PR/MR bzw. App "gut" ist, Anmerkungen an eine PR/MR hängen, ergänzen oder korrigieren will – auch wenn er nur "schau dir mal PR 57 an" oder "mach nen CR" schreibt.
---

# Code-Review von Pull Requests und Merge Requests

`<Skill>` steht für den Ordner dieser Datei.

**GitHub oder GitLab:** Die Plattform am Link erkennen: `github.com/…/pull/<nr>` ist GitHub, `<host>/…/-/merge_requests/<nr>` ist GitLab, auch auf einer eigenen Instanz. Ohne Link zeigt `git remote -v` im Repo, wohin es gehört. Die Befehle in dieser Datei sind für GitHub. Bei GitLab gelten Ablauf, Bewertung und die Regeln zum Schreiben genauso, Befehle, Format zum Posten, Fallstricke und Rechte stehen dann in [references/gitlab.md](references/gitlab.md). „PR“ steht in diesem Skill auch für eine MR.

Das Ergebnis eines CR sind **Anmerkungen an der PR**, keine Codeänderungen. Den Code ändert der Autor der PR. Deshalb in diesem Kontext keine Branches, Worktrees oder Commits anlegen und nichts „schnell selbst fixen“. Das gilt auch für Ergänzungen wie einen fehlenden CI-Workflow: Der kommt als Anmerkung mit fertigem Inhalt. Nur wenn der Nutzer ausdrücklich sagt, dass Claude selbst umsetzen soll, gilt etwas anderes.

## Ablauf

1. **PR und Zugriff klären**
   - `gh` liegt unter Windows oft nicht im `PATH` der Session, besonders wenn es erst nach dem Start installiert wurde. Dann direkt `& 'C:\Program Files\GitHub CLI\gh.exe'` aufrufen.
   - `gh` hängt an viele Ausgaben `hint:`-Zeilen an. Diese mit `| Select-String -NotMatch '^(hint:|\s+-|\s+gh event)'` herausfiltern.
   - Mit `gh auth status` prüfen, ob `gh` angemeldet ist. Fehlt die Anmeldung, siehe [Anmeldung](#anmeldung).
   - `gh pr view <nr> -R <owner>/<repo> --json number,title,headRefName,headRefOid,state` holen. `headRefOid` ist der Commit, auf den sich alle Zeilennummern beziehen.

2. **Code auf genau diesem Commit lesen**
   - Gibt es einen lokalen Klon, `git rev-parse origin/<branch>` mit `headRefOid` vergleichen.
   - Ist der Commit lokal vorhanden: `git archive <sha> <ordner> | tar -x -C <scratchpad>/pr<nr>src`. Das stört den Checkout des Nutzers nicht.
   - Fehlt er und `git fetch` geht nicht (keine Zugangsdaten), den Stand über `gh` holen: `gh api repos/<o>/<r>/tarball/<sha> > pr.tar.gz`, dann `tar -xzf pr.tar.gz -C <ordner> --strip-components=1`. Achtung: Das Archiv wendet die `.gitattributes` an, so wie der Checkout auf einem CI-Runner auch. Dateien können deshalb andere Zeilenenden haben als die Blobs im Repo.
   - `CLAUDE.md`, `AGENTS.md` und ähnliche Dateien im Repo lesen und notieren, für welche Ordner deren Regeln laut Text gelten.

3. **Prüfen, in zwei Durchgängen**
   - **Fehler:** Korrektheit, Nebenläufigkeit, Sicherheit, Fehlerbehandlung. Dafür kann der eingebaute Skill `code-review` mit der PR als Ziel laufen. Seine Funde trotzdem selbst am Code nachprüfen, bevor sie in die PR gehen.
   - **Taugt es für seinen Zweck:** Was für die Plattform typisch ist, siehe [references/pruefliste.md](references/pruefliste.md). Bei der Frage „ist das eine gute App?“ ist das der Schwerpunkt.

4. **Ergebnis im Chat zeigen**, auf Deutsch, nach Schwere sortiert, jeweils mit Bewertung nach [Bewertung](#bewertung) und `datei:zeile`. Dazu sagen, was nur aus dem Lesen des Codes stammt und was gebaut oder getestet wurde, und ob die PR wirklich die geprüfte ist. Ist die Zuordnung nicht sicher, offen sagen und nicht raten.

5. **An die PR hängen**, sobald der Nutzer das möchte. Ein „ja“ oder „häng das an die PR“ reicht. Ohne diese Zustimmung nichts posten, denn ein Post erscheint öffentlich unter seinem Account.
   - Standard ist **ein Review mit Inline-Kommentaren an den Dateien**, jeder Punkt mit Änderungsvorschlag, wo es geht. Ein Sammelkommentar nur, wenn der Nutzer das ausdrücklich will.
   - Streicht der Nutzer Punkte („mach ich später selbst“, „kannst du weglassen“), nur den Rest posten. Die gestrichenen Punkte auch nicht in einer anderen Anmerkung unterbringen.
   - Format und Fallstricke: siehe [Review posten](#review-posten).

6. **Kurz berichten:** Link zum Review, Anzahl der Kommentare, welche Vorschläge zusammengehören, und was ungetestet ist.

## Bewertung

Jede Anmerkung bekommt **eine Kategorie und eine Schwere**. Sie stehen am Anfang des Titels, im Chat wie an der PR: `**[Bug · hoch] Slot bleibt bei anderen Typen leer**`.

| Kategorie | Worum es geht |
|---|---|
| Bug | Code tut nicht, was er soll: falsche Werte, falsche Logik, Absturz |
| Sicherheit | Geheimnisse im Repo, fehlende Prüfung von Eingaben, exportierte Komponenten ohne Schutz, Signierung |
| Robustheit | Fehlerbehandlung, Nebenläufigkeit, Verhalten bei Netzwerkfehlern, Timeouts, Retry |
| Performance | unnötige Arbeit, Blockieren des Main-Threads, Akku, Speicher |
| Wartbarkeit | toter Code, Duplikate, unklare Struktur, fehlende Tests, vermischte Änderungen in einem Commit |
| Zweck/UX | Was Nutzer sehen: leere oder irreführende Anzeigen, Plattform-Konventionen (siehe Prüfliste) |
| Konvention | Regeln aus `CLAUDE.md` usw., Benennung, Kommentarsprache, Stil |

| Schwere | Bedeutung |
|---|---|
| kritisch | Datenverlust, Sicherheitslücke, Absturz, Build kaputt |
| hoch | Eine Funktion ist falsch oder fehlt für einen typischen Fall |
| mittel | Randfall, oder ein Wartbarkeitsproblem mit absehbaren Folgen |
| niedrig | Kleinigkeit, Geschmack, kosmetisch |

- Passen zwei Kategorien, die nehmen, die die Ursache am besten beschreibt. Beispiel: Ein leerer Slot ist ein Bug, wenn der Code fehlerhaft ist, aber Zweck/UX, wenn er wie gewollt arbeitet und die Anzeige nur ungünstig ist.
- Die Schwere bemisst sich an den Folgen für Nutzer und Projekt, nicht am Aufwand der Korrektur.
- Unsicher bei der Schwere: die niedrigere nehmen und im Text sagen, was sie erhöhen würde.
- Der Text des Reviews fasst die Bewertung in einer Tabelle zusammen, nur mit Zeilen für Kategorien, die vorkommen:

  ```
  | Kategorie   | kritisch | hoch | mittel | niedrig |
  |-------------|----------|------|--------|---------|
  | Bug         |          | 1    |        |         |
  | Robustheit  |          |      | 2      |         |
  ```

  Punkte im Text des Reviews, also außerhalb des Diffs, zählen mit.
- In der Folgerunde bekommen offene und neue Punkte ihre Bewertung erneut. Die Schwere kann sich ändern, wenn ein Umbau einen Punkt wichtiger macht. Das dann kurz sagen.

## Folgerunde: „der Entwickler hat das behoben, schau noch mal“

1. Neuen `headRefOid` holen. Was sich seit dem letzten geprüften Commit geändert hat, zeigt `gh api repos/<o>/<r>/compare/<alt>...<branch> --jq '.files[] | "\(.status) \(.filename)"'`. Den neuen Stand wie in Schritt 2 holen.
2. **Jeden bisherigen Thread gegen den neuen Code prüfen.** Die Threads liefert `reviewThreads` per GraphQL (`id`, `isResolved`, `path`, erster Kommentar mit `pullRequestReview.databaseId`). Ergebnis im Chat: was erledigt ist, kurz zusammengefasst, und was offen oder neu ist, ausführlich mit `datei:zeile`.
3. Den neuen Code genauso gründlich prüfen wie beim ersten Mal. Umbauten bringen oft neue Probleme, z. B. einen Hintergrundjob, der nie wieder beendet wird.
4. Nur die offenen und neuen Punkte als neue Runde posten. Der Text des Reviews sagt kurz, auf welchem Stand geprüft wurde.
5. **Erledigte Threads schließen**, wenn der Nutzer das möchte: mit `gh api graphql -f query='mutation{resolveReviewThread(input:{threadId:"<id>"}){thread{isResolved}}}'`. Threads des Nutzers selbst nur schließen, wenn sie wirklich vollständig erledigt sind. Das braucht *Contents: Read and write*, siehe [Anmeldung](#anmeldung). Fehlt das Recht, eine Liste der erledigten Threads geben, damit der Nutzer sie selbst schließen kann.

## Roter Build

- Den Lauf finden mit `gh run list -R <o>/<r> --branch <branch> --limit 5`. Die Schritte zeigt `gh run view <id> --json jobs`, das Log des fehlgeschlagenen Schritts `gh run view <id> --log-failed`.
- Die eigentliche Ursache suchen, nicht nur das Symptom melden. Prüfen, ob dahinter schon der nächste Fehler wartet.
- Bekannte Fälle:
  - **„Found unknown Gradle Wrapper JAR files“:** Prüfsumme der JAR mit `https://services.gradle.org/distributions/gradle-<version>-wrapper.jar.sha256` vergleichen. Ist die Datei kein gültiges ZIP, steckt meist eine `.gitattributes` dahinter, die Binärdateien als Text behandelt (`* text eol=crlf`). Dann hat `gradlew` auf dem Linux-Runner meist auch CRLF. Abhilfe: `*.jar binary` und `gradlew text eol=lf` nach der globalen Regel, den Wrapper neu erzeugen, `git add --renormalize .`.
- Liegt die Ursache in einer Datei außerhalb des Diffs, die Anmerkung inline an den fehlschlagenden Schritt im Workflow hängen, sofern der im Diff liegt. Sonst als normalen PR-Kommentar.

## Review posten

Das Review wird als JSON gebaut und mit `gh api -X POST repos/<owner>/<repo>/pulls/<nr>/reviews --input <datei>` gesendet:

```json
{
  "commit_id": "<headRefOid>",
  "event": "COMMENT",
  "body": "Kurzer Überblick mit Bewertungstabelle. Vorschläge sind aus dem Code abgeleitet, nicht gebaut.",
  "comments": [
    {"path": "app/src/Foo.kt", "start_line": 10, "line": 12, "side": "RIGHT", "start_side": "RIGHT",
     "expect": "fun foo(", "body": "**[Bug · hoch] Titel**\n\nWarum.\n\n```suggestion\n<Ersatz für Zeile 10–12>\n```"}
  ]
}
```

- **`event` ist immer `COMMENT`.** `APPROVE` oder `REQUEST_CHANGES` nur auf ausdrücklichen Wunsch, denn das ist eine Entscheidung des Nutzers.
- **Vor dem Senden die Anker prüfen:** `python <Skill>/scripts/pruefe_anker.py <entwurf.json> <ausgabe.json> --repo <klon> [--src <ordner>]`. Das Skript prüft, ob in jeder Zeile `start_line` (bzw. `line`) der Text aus `expect` steht. Ist alles in Ordnung, entfernt es `expect` und schreibt das sendefertige JSON. Ein falscher Anker ist schlimmer als keiner, weil die Suggestion dann den falschen Code ersetzt.
- **Eine Suggestion ersetzt genau die Zeilen `start_line` bis `line`.** Die Einrückung muss stimmen. Eine leere Suggestion (` ```suggestion\n``` `) löscht die Zeilen. Kommentiert werden können nur Zeilen, die im Diff liegen. Bei neuen Dateien ist das jede Zeile.
- **Zusammengehörige Vorschläge passend halten:** Ändert ein Vorschlag eine Signatur, einen Namen oder einen Typ, müssen alle anderen Vorschläge genau diese neue Form verwenden. Das gilt auch für Umbenennungen, die an anderer Stelle angemerkt werden. Wurde z. B. ein falscher Produktname angemerkt, darf er in den eigenen Vorschlägen nicht wieder auftauchen. Im Kommentar sagen, welche Vorschläge nur zusammen kompilieren.
- Nötige Imports und neue Abhängigkeiten nennen. Was nicht in eine Suggestion passt, z. B. neue Dateien, als Code-Block mitgeben.
- Kommentare schreiben in der Sprache und nach den Regeln des Repos. Ohne Vorgabe auf Deutsch, mit korrekten Umlauten.
- **Anmerkungen kurz fassen.** Ein Inline-Kommentar besteht aus Titel mit Bewertung, ein bis drei Sätzen zu Problem und Folge, und dem Vorschlag. Keine Herleitung, wie der Fehler gefunden wurde, keine Wiederholung dessen, was der Code ohnehin zeigt, und keine Alternativen, die nicht empfohlen werden. Code nur so weit zeigen, wie er sich ändert, den Rest mit `// … unverändert …` abkürzen. Der Text des Reviews hat höchstens ein paar Zeilen plus Bewertungstabelle. Punkte außerhalb des Diffs stehen dort je in einem Satz mit `datei:zeile`. Hinweise wie „aus dem Code abgeleitet, nicht gebaut“ einmal im Text des Reviews, nicht in jedem Kommentar.
- **Ein Punkt pro Kommentar.** Fällt beim Schreiben ein zweiter Punkt auf (z. B. „gehört in eine eigene PR“), wird er eine eigene Anmerkung mit eigener Bewertung, an einer passenden Zeile oder im Text des Reviews. So lässt sich jeder Punkt einzeln umsetzen, beantworten und abhaken.

### Fallstricke

- **Vor dem Senden** noch einmal prüfen, ob `headRefOid` unverändert ist. Hat sich die PR bewegt, die Anker neu prüfen.
- **HTTP 422 „one pending review“:** Der Nutzer hat an der PR einen eigenen, unveröffentlichten Review-Entwurf. Diesen nicht abschicken, nicht löschen und nicht verändern. Den Nutzer fragen: selbst abschicken, verwerfen, oder die eigenen Kommentare in seinen Entwurf aufnehmen.
- **HTTP 5xx beim POST:** Das Review kann trotzdem angelegt worden sein. Erst `gh api repos/<o>/<r>/pulls/<nr>/reviews` abfragen und nur senden, wenn es wirklich fehlt. Sonst entstehen Duplikate.
- **Später korrigieren:** einen einzelnen Kommentar mit `gh api -X PATCH repos/<o>/<r>/pulls/comments/<id> -F body=@datei.md`, den Text eines Reviews mit `-X PUT …/pulls/<nr>/reviews/<id>`. Einen Kommentar löschen nur, wenn der Nutzer das sagt. Vorher Autor und Anfang des Texts prüfen.

## Anmeldung

- Das Token von `gh` liegt im Schlüsselbund **des Windows-Benutzers**. Läuft Claude unter einem anderen Benutzer, sieht es die Anmeldung des Nutzers nicht.
- Dem Nutzer empfehlen, ein **fine-grained Token** anzulegen: nur dieses Repo, kurze Laufzeit. Ein voller Login gibt Claude Zugriff auf alles, was der Account darf. Das offen sagen, wenn der Nutzer danach fragt. Welche Rechte wofür nötig sind:

  | Recht | Wofür |
  |---|---|
  | *Pull requests: Read and write* | PR lesen, Reviews und Kommentare posten, ändern, löschen |
  | *Contents: Read-only* | Dateien, Compare, Tarball |
  | *Actions: Read-only* | `gh run list/view`, Logs eines roten Builds |
  | *Commit statuses* bzw. *Checks: Read-only* | `gh pr checks` |
  | *Issues: Read and write* | Issues anlegen, wenn Punkte außerhalb der PR ausgelagert werden. Ohne das Recht kommt „Resource not accessible by personal access token (createIssue)“. |
  | *Contents: Read and write* | Threads schließen (`resolveReviewThread`). *Pull requests: write* reicht dafür nicht, sonst kommt FORBIDDEN („Resource not accessible by personal access token“). Ein engeres Recht gibt es nicht. GitHub dokumentiert das nicht offiziell, mehrere Praxistests bestätigen es (github/gh-aw#35726, community discussion #44650). Das Recht erlaubt auch Pushen. Deshalb nicht darum bitten, sondern dem Nutzer sagen, dass er die Threads sonst selbst über „Resolve conversation“ schließt. |

  Bei einem 403 das fehlende Recht nennen und nicht mit anderen Wegen herumprobieren.
- Anmelden lässt sich der Nutzer selbst, mit dem Token in der Zwischenablage, über das Eingabefeld der Session. Die `!`-Shell ist eine Bash:
  `! powershell.exe -NoProfile -Command "Get-Clipboard | & 'C:\Program Files\GitHub CLI\gh.exe' auth login --with-token"`
- `gh auth login --with-token` wartet ohne Ausgabe auf Eingabe. Wirkt der Befehl wie hängend, ist das der Grund.
- Ist `gh` noch nicht installiert, z. B. `choco install gh -y`. Das braucht eine PowerShell **als Administrator**, also den Befehl dem Nutzer geben, nicht selbst ausführen.
- Das Token nie ausgeben und nie in Dateien schreiben. Am Ende anbieten, sich mit `gh auth logout` wieder abzumelden.
