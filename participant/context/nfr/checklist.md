# Checklist: quality and operational areas

A story says what the system does. This checklist asks what else must be true for it to work on a real day.
Walk every area for every story. An area is never skipped: it gets a requirement, or a reason why it does not
apply.

## The seven areas

Each area has a short code, used in the numbers of its entries, and fixed questions. Ask every question.

| Code | Area | Ask |
|---|---|---|
| PERF | Performance | How long may each step the user waits for take? For how many of the users? Under how much load: how many at once, how many a day? |
| ACC | Accessibility | Can every step be done with a keyboard alone? With a screen reader? Is every message readable without colour or sight of the page? |
| SEC | Security | What could someone do or see here that they should not? What is taken that is worth stealing? What stops one person acting as another? |
| PRIV | Privacy | What personal data is taken? What is each piece used for, and for nothing else? How long is it kept, and who may see it? |
| AVAIL | Availability | When must this work? What does the user see when a service it depends on is down? Is anything lost or done twice when it comes back? |
| AUD | Auditability | Afterwards, can we show what happened, when, and on whose action? What must be recorded, and what must not be? |
| SUP | Supportability | When a customer reports a problem, what does the support team need to find the case? Can they see what went wrong without a developer? |

## The three kinds of entry

Every entry has a heading: its number, then its kind. For example `### PERF-1 · REQUIREMENT`.

**REQUIREMENT.** Something a test could fail.

- `Requirement:` one sentence.
- `Do:` what the person verifying does. An action, with the values it needs.
- `See:` what they must then see for the requirement to hold: a number with its unit, a limit, or something
  that is plainly there or plainly not. If nothing can be written here, it is not a requirement yet.
- `Tied to:` the story's criteria it bears on, such as `AC-01`, or `NEW` when the story has nothing on it.
- `Tester verifies:` `yes` or `no`. If `no`, say who does.

**NUMBER NOT KNOWN.** The shape of a requirement, with its number missing. Never invent the number. The same
kind is used when what is missing is not a number but another fact the requirement turns on, such as which
roles or which standard.

- `Requirement:` one sentence, with `[not known]` where the number or the fact belongs.
- `Question:` what must be answered to fill the gap.
- `Owner:` the role that must answer. A role, not a person's name.
- `Tied to:` as above.
- `Tester verifies:` as above; it applies once the number is given.

**NOT APPLICABLE.** The area, or a question of it, has nothing to ask of this story.

- `Reason:` why, in a sentence that names something about this story. "Out of scope" alone is not a reason.

## Words a person cannot see

None of these may stand in a `Requirement:` or a `See:` line. The check reads this list from here.

Vague words: fast, faster, quick, quickly, slow, slowly, secure, securely, safe, safely, easy, easily, simple, simply, reliable, reliably, robust, intuitive, user-friendly, efficient, efficiently, scalable, reasonable, reasonably, acceptable, adequate, appropriate, appropriately, good, timely, promptly, soon, seamless, seamlessly, responsive, performant

## Rules

1. Every area has at least one entry.
2. A requirement is not a criterion of the story said again. "The order is placed" is the story's. "The order
   is placed within 3 seconds" is a quality requirement.
3. "Fast", "secure", "easy", "reliable" and words like them are not something a person can see. They do not
   belong in a `See:` line.
4. An area is marked not applicable only when its questions were asked and have no answer for this story. Not
   because the answer is hard to find.
