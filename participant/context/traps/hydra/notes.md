# Notes: the three-system hydra

"I" is the participant. "The assistant" is the AI coding assistant that worked with me. Everything here
is made up.

## 1. How the work was linked across the systems

By a link that a person stated, naming each record by its permanent identity. In the fixture the
delivery lead says, in a planning sheet, that these three records are the same work:

    | W-01 | `jira:52412` | `trello:6b01c4a00000000000000b12` | `github:I_kwFIX0588` | the delivery lead, in the planning sheet PS-9, row 01 |

Nothing was worked out from a title. That matters here, because the repository's record does not look
like the other two. A person sees it as issue #88, not PAY-412, and its title was changed to "Handle
split refunds". A workflow that matched on titles would have treated it as different work and found
nothing to compare. From `logs/hydra-run.txt`:

    W-01  title     jira   against github  different       "Refund partial payments" against "Handle split refunds"

The changed title is listed as a difference. It is not a contradiction, and it did not unlink the work.

The cost of linking this way: a link is a person's claim. If the delivery lead linked the wrong records,
the report would show "contradictions" between two things that were never the same, and could not tell.

## 2. The contradiction that was hardest to see

The owner. Before the run I said it would be, because each system has someone assigned.

My approved tool compares whether someone is assigned, not who. Each of the three systems had exactly
one person assigned, so it reported agreement three times. They were three different people:

    W-01  owner: DIFFERENT (3 different people named). The approved tool said on "assigned": agree.

It could only be seen with something the records do not contain: a statement of which account in each
system belongs to which person. Each system names people its own way. So the owner check uses a
who-is-who table that a person stated, and says "cannot tell" for an account that is not in it.

Two other things were hard to see, and the workflow still does not see them:

- **The failing build.** It is in the repository's record as a sentence. Nothing reads it. The board's
  "In Review" against the repository's "open" is reported as not comparable, which is right as far as it
  goes, and says nothing about the build.
- **Whose side a sentence takes.** The approved tool names no winner. But for status it asks who changed
  the repository "after jira had said "done"". Asked who that sentence sends a person to question, I
  chose, from three options: whoever touched the repository. The time it relies on is when a whole
  record last changed, not when the status changed.
