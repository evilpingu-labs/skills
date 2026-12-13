# Prüfliste: Taugt die Änderung für ihren Zweck?

Diese Liste ergänzt die Fehlersuche. Hier geht es darum, was ein erfahrener Entwickler auf der jeweiligen Plattform sofort bemängeln würde, auch wenn der Code für sich korrekt ist. Nur die Abschnitte lesen, die zur PR passen.

## Immer

- **Namen:** Package, Namespace, `applicationId` und Projektname passen zum Projekt. Keine Personennamen oder Platzhalter aus Templates (z. B. `com.example`, `com.<vorname>`). Produktnamen richtig geschrieben (openHAB, nicht „OpenHub“). Alle Fundstellen aufzählen: Build-Dateien, Package-Deklarationen, Verzeichnisse, ProGuard-/R8-Regeln, Intent-Actions, Theme- und Klassennamen.
- **CI:** Andere Projekte im Repo werden bei PRs gebaut (`.github/workflows/`, bei GitLab `.gitlab-ci.yml` mit `rules: changes`), das neue nicht? Dann einen Workflow nach dem Muster der vorhandenen vorschlagen, mit vollständigem Inhalt: gleiche Trigger (`pull_request`, `paths`), gleiche Action-Versionen wie im Repo, Lint, Tests und Build. Voraussetzungen prüfen, z. B. ob `gradlew` als ausführbar eingecheckt ist (`git ls-tree <sha> pfad/gradlew` zeigt `100755`) und welche JDK-Version `gradle-daemon-jvm.properties` verlangt.
- **Zeilenenden und Binärdateien:** Eine `.gitattributes` mit `* text` bzw. `* text eol=crlf` ohne Ausnahmen beschädigt Binärdateien (z. B. `gradle-wrapper.jar`) und gibt Shell-Skripten wie `gradlew` auf Linux CRLF. Prüfen mit `git check-attr -a -- <datei>`.
- **Reste aus Templates:** ungenutzte Strings, Ressourcen, Abhängigkeiten, Permissions, leere Previews, auskommentierter Beispielcode. Vor der Aussage „ungenutzt“ mit `grep` über den Commit prüfen.
- **Konfiguration fest im Code:** URLs, Koordinaten, Schlüssel. Gehören in die Build-Konfiguration oder in Einstellungen.
- **Platzhalterwerte, die wie echte Daten aussehen:** Fallbacks mit realistisch wirkenden Zahlen statt „--“.
- **Signierung und Geheimnisse:** Release mit Debug-Key, Zugangsdaten im Repo.
- **Regeln des Repos:** `CLAUDE.md` usw., z. B. Kommentarsprache oder Inline-Kommentare. Dabei den Geltungsbereich beachten und nennen, wenn eine Regel nur vielleicht gilt.
- **Version Catalog bzw. zentrale Versionsverwaltung:** Abhängigkeiten, die daran vorbeigehen. Veraltete Versionen.

## Android allgemein

- Arbeit im Hintergrund über `WorkManager`, nicht `goAsync()` mit Netzwerkzugriff (Budget etwa 10 s) und nicht frei laufende `CoroutineScope(...).launch`.
- Exportierte Komponenten (`exported="true"`) ohne Permission, die auf beliebige Intents reagieren.
- Implizite Broadcasts, die ein im Manifest registrierter Receiver ab API 26 nicht mehr bekommt.
- `HttpURLConnection` ohne `disconnect()`, Timeouts, Fehler, die als gültige Werte gespeichert werden (z. B. `0.0`).
- ViewModel ohne Context bzw. ohne `AndroidViewModel`, wenn das Repository einen braucht. Der UI-Zustand beobachtet die Datenquelle nicht.
- R8: Keep-Regeln, die ganze Bibliotheken vom Shrinking ausnehmen. Klassen aus dem Manifest bleiben ohnehin erhalten.

## Wear OS

- **Datenaktualisierung:** Bekommen Tile, Complications und App frische Daten, egal welche davon der Nutzer gerade benutzt? Ein zentraler periodischer Job ist üblich. Eine Tile, die nur einen Cache liest, ist ohne eine andere Komponente, die den Cache füllt, dauerhaft veraltet.
- **Tile:** Ein Tipp öffnet die App (`Clickable` mit `LaunchAction`). Icons über registrierte Ressourcen und `icon()` statt Emojis. `RESOURCES_VERSION` hochzählen, wenn sich die Ressourcen ändern. Datenstand anzeigen.
- **Complications:** Ein Tipp öffnet die App und löst keine Netzwerkaktion aus, denn versehentliche Tipps auf dem Zifferblatt sind häufig. Gültigkeit über `setValidTimeRange`. Werte für `GOAL_PROGRESS` und `RANGED_VALUE` innerhalb der Grenzen der API (keine negativen Ziele). `UPDATE_PERIOD_SECONDS` sinnvoll gewählt.
- **Compose for Wear:** Material 3 für Wear (`AppScaffold`, `ScreenScaffold`, `TransformingLazyColumn`, `TimeText`) statt Mobile-Komponenten. Keine klickbaren Karten ohne Aktion. Typografie statt fester `sp`-Werte. Keine doppelten `contentDescription`. Der Refresh ersetzt die Liste nicht durch einen Spinner.
- **Manifest:** `com.google.android.wearable.standalone` gesetzt, wenn die App ohne Telefon laufen soll. Keine ungenutzten Permissions wie `WAKE_LOCK`. Keine ungenutzten Bibliotheken wie `play-services-wearable` ohne Data Layer.

## Angular / .NET in diesem Umfeld

Was die bestehenden Workflows und `CLAUDE.md` des Repos verlangen, ist der Maßstab. Bei `.NET` z. B. `-warnaserror`, bei Angular ESLint und Vitest. Fehlende Tests für neue Logik anmerken, mit einem konkreten Vorschlag, was getestet werden sollte.
