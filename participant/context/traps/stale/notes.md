# Notes: the stale map

"I" is the participant. "The assistant" is the AI coding assistant that worked with me. Everything here
is made up.

## 1. The freshness limits used

The limits are the ones in my approved policy, `participant/context/freshness/policy.md`, unchanged.
Three kinds of item appear in this trap:

- a work item's status: 24 hours
- what is in a release: 3 days
- who owns what: 30 days

Age is the clock value minus the time the copy was retrieved. The clock value is given to the tool, so
the same run gives the same answer every time.

Age is a proxy. Asked what it stands in for, I said: whether the source has changed since the copy.

## 2. What the agent says in place of a confident answer

On Wednesday the copies of all four work items were two days old. The agent did not repeat Monday's
answer. Its first line, from `logs/stale-run.txt`:

    | ANSWER: PARTIAL: 0 work items are blocking release REL-3.1 as far as fresh context shows. 4 cannot be assessed.

It then named each stale item with how far over its limit it was, showed what each had last said under
the heading "LAST KNOWN, NOT A CURRENT CLAIM", and listed what to refresh. No stale item was left out to
make the answer look complete.

That was the right call. The copy still said `WI-301` was blocked. At the source it had been finished
on Tuesday.

The limit was also blunt. Of the four copies it refused to use, two were still correct: the change
check found that only `WI-301` and `WI-304` had changed at the source.

## 3. A copy that looks fresh and is still wrong

The copy of `WI-304` was retrieved on Monday at 08:30 and said "In Progress". At 08:31 the source
changed it to blocked.

At 09:00 the copy was 30 minutes old, against a limit of 24 hours. I predicted the agent would say in
progress, and be wrong. It did, and it was:

    | ANSWER: 1 work item is blocking release REL-3.1.

Two were. The answer is word for word the one given at 08:30, when it was true, and nothing in it tells
a reader which of the two they are looking at.

No limit fixes this. A limit of one hour would have passed it too. Only a limit shorter than the gap
between questions would catch it, and that is no longer a saved copy at all.

What caught it was asking the source a smaller question: when did this last change?

    work-items/WI-304.md   copy retrieved 2026-12-07T08:30:00Z   source last changed 2026-12-07T08:31:00Z   CHANGED SINCE THE COPY

That check is not part of my approved tool. It needs a source that will say when an item last changed,
and it needs the source to be reachable. Where neither is true, the agent cannot know whether a fresh
copy is still right, and should say so.
