#!/bin/sh
# UserPromptSubmit-Hook: Enthält der Prompt einen GitHub-PR- oder GitLab-MR-Link, bekommt Claude den Hinweis, den Skill code-review-pr zu nutzen.
if grep -qE 'github\.com/[^/ "]+/[^/ "]+/pull/[0-9]+|/-/merge_requests/[0-9]+'; then
  printf '%s' '{"hookSpecificOutput":{"hookEventName":"UserPromptSubmit","additionalContext":"Der Prompt enthält einen Link zu einer GitHub-PR oder GitLab-MR. Rufe dafür den Skill code-review-pr auf (Code-Review bzw. Folgerunde), sofern der Nutzer nicht ausdrücklich etwas anderes mit der PR vorhat."}}'
fi
exit 0
