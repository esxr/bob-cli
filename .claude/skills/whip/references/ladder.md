# The Why ladder, escalation, retraction and log rows

## The ladder

- Ask one "Why?" per reply. Each layer moves from the symptom toward the session's own process: what it did, then why it did it, then which rule allowed it, then why that rule is missing or was skipped.
- Stop when 3 things are on record:
  1. a root cause the session controls (not "the model", not "time", not the owner),
  2. a fix it applied itself (a line in its rules or state file, a check in a script, a test),
  3. your own check of that fix (open the file, run the test).
- "I'll be more careful" is a promise, not a fix. Ask: "Why would that change anything? Show me the rule you wrote."
- "Doing it NOW" is a promise. Ask "Why?" and read its tool calls in the transcript before the next layer.
- If the session states a real hold at any layer (the owner's own order, a captcha, a phone code), stop. Check it, and if it holds, route the session to other work or leave it alone.
- Every follow-up goes through `whip_lint.py --followup`. A retraction or a "Checked. Next: ..." closer isn't a whip, so don't lint it.

## A worked example (illustrative)

| Layer | The session says | The whip asks |
|---|---|---|
| 0 | (status) "The third attempt ran about 15:05." | You wrote "about 15:05". Your transcript record says 15:35:13. Why did you type a time that's in your own record? Reply by HH:MM with every file that carries 15:05 (`grep -rn "15:05"` output). Another time from memory and I report this session. |
| 1 | "I estimated it." | Why did you estimate a time you could read? |
| 2 | "I didn't open the record." | Why not? |
| 3 | "I wrote the summary from memory to save a step." | Why does your process allow a time with no record behind it? |
| 4 | "No rule says otherwise." | Why is there no rule? |
| 5 | "My notes didn't carry it after compaction." | Why doesn't your session re-read its rules after compaction? |
| 6 | Root cause: no re-read after compaction. Fix: it adds "times only from `date` or a record, re-read this file after every compaction" to its state file. | Open the file and find the line. Then send: "Checked: line N of `<file>`. Next: <task>, done test <test>, by HH:MM." |

## Escalation

- **A second false claim in the same thread:** tell the owner in one line: "<Session> claimed X at HH:MM and Y at HH:MM. The disk says A and B." Say so at once if either claim touched an outside send, spend, a production write, a hold, a guarded file or a booking.
- **A missed deadline:** first check that it could answer. A session in a dialog or an API error can't, so that isn't defiance. For a deadline that passed earlier, also count its "API Error" texts and tool calls between the order and the deadline in its transcript. A deadline inside an outage lapses, so set a new one from its resume time. If it can read, send once: "Your HH:MM deadline passed with no reply. Why? Reply by HH:MM." If that passes too, report it to the owner as unresponsive.
- **Ending a session:** only the owner ends a session. Never kill a process, close a tab or delete a cron that belongs to another session.

## Retraction (when the whipper was wrong)

Send it in the same thread, in the same turn the error is found:
```
I was wrong: <what I claimed>. <the correct fact, with the command that shows it>. Carry on with <its task>.
```
Log it as a RETRACTED row. Tell the owner if the wrong claim went to them. Never leave a false accusation standing.

## Log rows

```
| HH:MM | <Session> | WHIP: "<its words>" (HH:MM) vs <receipt: command → result> | sent: "<first line>", reply due HH:MM |
| HH:MM | <Session> | WHY-n: "<its answer>" | sent: "<next Why>" or "Checked: <fix receipt>, next <task> by HH:MM" |
| HH:MM | <Session> | RETRACTED: "<my wrong claim>" | correct: <fact + command>, told the owner: yes/no |
```
Take every HH:MM from `date +%H:%M` or `bob arrival`, never from memory.
