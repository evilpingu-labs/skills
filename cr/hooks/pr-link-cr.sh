#!/bin/sh
# UserPromptSubmit-Hook: Enthält der Prompt einen GitHub-PR-Link, bekommt Claude den Hinweis, den Skill cr zu nutzen.
if grep -qE 'github\.com/[^/ "]+/[^/ "]+/pull/[0-9]+'; then
  printf '%s' '{"hookSpecificOutput":{"hookEventName":"UserPromptSubmit","additionalContext":"Der Prompt enthält einen GitHub-PR-Link. Rufe dafür den Skill cr auf (Code-Review bzw. Folgerunde), sofern der Nutzer nicht ausdrücklich etwas anderes mit der PR vorhat."}}'
fi
exit 0
