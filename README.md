# Skills

Sammlung von Skills für [Claude Code](https://claude.com/claude-code). Jeder Unterordner ist ein eigenständiger Skill mit `SKILL.md`, Skripten und eigener Beschreibung.

| Skill | Zweck |
|---|---|
| [anno117-spielstand](anno117-spielstand/) | Anno-117-Spielstände lesen und bearbeiten |
| [claude-code-sandbox](claude-code-sandbox/) | Claude Code unter einem eingeschränkten Windows-Nutzer betreiben |
| [cr](cr/) | Code-Review von GitHub-PRs, Anmerkungen inline mit Änderungsvorschlägen an die PR |

## Einbinden

Den Ordner eines Skills nach `~/.claude/skills/` kopieren oder dorthin verlinken, z. B. unter Windows:

```
mklink /J "%USERPROFILE%\.claude\skills\anno117-spielstand" "<Repo>\anno117-spielstand"
```

Für `cr` gibt es zusätzlich einen optionalen Hook: [`cr/hooks/pr-link-cr.sh`](cr/hooks/pr-link-cr.sh) sorgt dafür, dass Claude den Skill startet, sobald ein GitHub-PR-Link im Prompt steht. Einbinden in `~/.claude/settings.json`:

```json
"hooks": {
  "UserPromptSubmit": [
    { "hooks": [ { "type": "command", "command": "bash ~/.claude/skills/cr/hooks/pr-link-cr.sh", "timeout": 5 } ] }
  ]
}
```

## Rechte

Die MIT-Lizenz gilt nur für den Code und die Texte in diesem Repo. Die Spiele, auf die sich einzelne Skills beziehen, und deren Marken gehören ihren Rechteinhabern – „Anno“ ist eine Marke von Ubisoft Entertainment bzw. ihren Tochtergesellschaften; alle Rechte an Anno liegen bei Ubisoft. Die Skills sind inoffizielle Fan-Projekte und nicht mit den Rechteinhabern verbunden.

Lizenz: [MIT](LICENSE)
