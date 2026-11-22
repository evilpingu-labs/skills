#!/bin/sh
# UserPromptSubmit-Hook: Enthält der Prompt einen GitHub-PR-Link, bekommt Claude den Hinweis, den Skill code-review-pr zu nutzen.
if grep -qE 'github\.com/[^/ "]+/[^/ "]+/pull/[0-9]+'; then
  printf '%s' '{"hookSpecificOutput":{"hookEventName":"UserPromptSubmit","additionalContext":"Der Prompt enthält einen GitHub-PR-Link. Rufe dafür den Skill code-review-pr auf (Code-Review bzw. Folgerunde), sofern der Nutzer nicht ausdrücklich etwas anderes mit der PR vorhat."}}'
fi
exit 0
