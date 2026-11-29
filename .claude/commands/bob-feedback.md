---
description: Post feedback about bob as a private issue on esxr/bob (bob feedback)
argument-hint: <description>
allowed-tools: Bash(BOB_FEEDBACK_REPO=esxr/bob bob feedback:*)
---
Post the person's feedback about bob as an issue on the private repo esxr/bob, with `bob feedback` and their own gh (owner, 14 Nov 2026: "from now on /bob-feedback should commit (from my account) to the private repo").

The description, as typed:

$ARGUMENTS

1. If the description above is empty, ask what to post and stop.
2. Post it unchanged, through stdin so no quote in it breaks the shell. Typing `/feedback` is the person's yes for this one issue:

   ```bash
   BOB_FEEDBACK_REPO=esxr/bob bob feedback --yes - <<'BOB_FEEDBACK_END'
   <the description, exactly as typed>
   BOB_FEEDBACK_END
   ```

   Don't add to it, fix it or summarise it. Pass `--title "..."` only when the person gave a title. Keep each "[Image #N]" as typed: bob finds those pasted images in this session and links them in the issue.
3. Reply with the issue URL bob prints. The issue is private (esxr/bob). Never post to esxr/bob-releases from this command.
4. If bob refuses (a secret, a session or group name, or a folder in the text; gh signed out), show its reason and stop. Don't mask or cut the flagged part and post again: ask the person for new words, and post those with `/bob-feedback`.
