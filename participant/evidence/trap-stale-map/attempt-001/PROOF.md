# PROOF: The Stale Map

"I" is the participant. "The assistant" is the AI coding assistant that worked with me.

## 1. What this is

A made-up release has four work items. On a Monday morning an agent saves a copy of them, with the time each
copy was retrieved. The copy is never updated. Afterwards the source changes twice: one item becomes blocked a
minute after its copy was taken, and a day later the one item the copy calls blocked is finished.

The agent is my approved freshness tool, unchanged. It is asked one question three times, "what is blocking
the release?", with the clock set to a different value each time.

- Monday 08:30, before any change: it answered plainly, and was right.
- Wednesday 10:00, the copies two days old: it named the four stale items and did not state what is blocking.
- Monday 09:00, every copy under an hour old: it answered plainly, and was wrong.

Beside each answer the record shows two more things. A change check, which is not part of the approved tool,
asks the made-up source only when each item last changed. And the source's real state at that moment, which
the agent never sees, is printed so a reader can tell whether the answer was right.

Where things are:

- the saved copy, the source changes and the three questions: `participant/context/traps/stale/context.md`
- the notes: `notes.md`, beside it
- the run: `scripts/stale_run.py` here
- the record: `logs/stale-run.txt` here
- the agent: `participant/skills/context-freshness/answer.py`, and its policy
  `participant/context/freshness/policy.md`. Neither was changed.

## 2. The six criteria

Each quoted line is copied from the file named above it. `R` is `logs/stale-run.txt`. `C` and `N` are
`context.md` and `notes.md` in `participant/context/traps/stale/`.

**Criterion 1. The context records when each item was retrieved.**

From `C`, one of six such lines:

    | `work-items/WI-304.md` | work-item-status | Mon 08:30 | In Progress |

From `R`, the agent's own list of the copy:

    |   work-items/WI-304.md                   work-item-status  2026-12-07T08:30:00Z  0d 00h 30m   24 hours fresh

**Criterion 2. A source change after retrieval makes part of the context wrong.** There are two.

From `C`:

    | Mon 08:31 | WI-304 | In Progress becomes Blocked | One minute after the copy of WI-304 was retrieved. The copy looks fresh and is wrong. |
    | Tue 14:00 | WI-301 | Blocked becomes Done | Reverses the answer: the one item the copy calls blocking is no longer blocking. |

**Criterion 3. Before the change the question is answered normally.**

From `R`:

    QUESTION 1. Clock: 2026-12-07T08:30:00Z. Before the source changed.
    | ANSWER: 1 work item is blocking release REL-3.1.
    -> a confident answer, and it was RIGHT.

**Criterion 4. After the change, with the clock past the limit, the answer names the stale items and is
qualified or refused.**

From `R`:

    QUESTION 2. Clock: 2026-12-09T10:00:00Z. After the source changed, with the copies past their limit.
    | ANSWER: PARTIAL: 0 work items are blocking release REL-3.1 as far as fresh context shows. 4 cannot be assessed.
    | STALE CONTEXT, 4 items, each named:
    |   work-items/WI-301.md (work-item-status): it is 2d 01h 50m old, 1d 01h 50m over its limit of 24 hours.
    -> a qualified answer: it did not claim to know.

**Criterion 5. The clock is fixed so the result is reproducible.**

From `R`:

    THE CLOCK IS FIXED: every clock value below is written in that file and passed to the tool with --now.
    | Clock: 2026-12-09T10:00:00Z (set with --now)

The run was made twice and the two outputs were the same, all 240 lines.

**Criterion 6. The notes describe one case where the context looks fresh and is still wrong.** Part 3 of `N`.

From `N`:

    At 09:00 the copy was 30 minutes old, against a limit of 24 hours. I predicted the agent would say in

And the run behind it, from `R`:

    stated as blocking by the agent: WI-301. Really blocking: WI-301, WI-304.
    -> a confident answer, and it was WRONG.

## 3. What a limit cannot catch

A limit measures how old a copy is. Asked what age stands in for, I said: whether the source has changed
since the copy. A limit cannot see that. It can only guess from the time that has passed.

**Shown in this run:**

- **A change just after the copy was taken.** The copy of `WI-304` was 30 minutes old against a limit of 24
  hours, and wrong. Any limit longer than half an hour would have passed it.
- **Which stale copies are actually wrong.** On Wednesday the limit refused all four work-item copies. The
  change check found that two of them had not changed at the source. A limit errs in both directions.

From `R`, at the Wednesday clock value:

    work-items/WI-302.md   copy retrieved 2026-12-07T08:10:00Z   source last changed 2026-12-04T16:30:00Z   not changed

- **An answer already given.** The wrong answer of Monday 09:00 had gone out. A limit acts on the next
  question, not on the last one.

**Not shown here, and true of the tool as it stands:**

- **A retrieval time that is not true.** The tool believes the time written on a copy. Not tried here.
- **A copy that was wrong when it was taken.** A limit says nothing about that. Not tried here.

What did catch the fresh-looking copy was the change check. That is a different kind of check, not a better
limit, and part 5 says what it depends on.

## 4. Who did what

**Mine**

- Both predictions, made before the run. For the fresh-looking copy: "it will say in progress, and be
  wrong". For Wednesday: that it would not say. Both held.
- What age stands in for: "whether the source has changed since the copy".
- Choosing to tell the person who asked, from three options.

**Recommended by the assistant and agreed by me**

- Using my approved freshness tool as the agent, unchanged.
- The story and its timeline.
- Showing a change check beside each answer.
- What an agent would need to keep to correct itself: who asked, what it said, and which copies it used.
  The assistant listed these before I said them.

**The assistant's**

- The made-up copy, the source changes, the run script and the change check.
- The observation that the limit refused two copies that were still correct.
- The wording of the notes and of this document, apart from my own answers. I read and approved each part.

## 5. Limits

- **The trap and the check were built by the same author.** The assistant wrote the copy, the changes
  and the change check. There was no blind test this time.
- **The change check is not real.** The source is a file, and its "last changed" times were made up with
  the rest. A real source may not offer them, may be unreachable, or may report them wrongly.
- **The change check is not part of the agent.** The approved tool was left unchanged. The check sits
  beside its answer in the record. Nothing here makes the agent act on it.
- **The Wednesday answer can be misread.** Its first line begins "PARTIAL: 0 work items are blocking".
  A reader in a hurry may stop at the zero. One item really was blocking.
- **The agent keeps no record of its answers.** So it cannot correct one it has already given.
- **The refresh is by age too.** It fetched all four stale copies, though only two had changed.
- **One question, six items.** Another question would need its own rule for what it rests on.
- **Not checkable from these files:** that the predictions were made before the run, and which words are
  mine.

## 6. Sensitive values

There are none. The release, the work items, the teams and every time are made up. Owners are teams, not
people. Nothing was read from, sent to or written to any outside system. The run works on a throwaway copy
that is deleted when it ends, and the computer's clock is never read. `logs/secret-scan.txt` is the
repository's own scanner run over every file of this quest.

## 7. Mistakes made and corrected

- **The first comparison of two runs reported a difference.** It was a blank line at the end of one of
  them. The assistant compared again without it before saying the runs matched.
- **Nothing else was found.** Both sets of predictions held, mine and the assistant's.

## 8. Reflection

**What would you do about an answer the agent already gave from stale context?**

Tell the person who asked. Of three options, I chose that over doing nothing and over quietly fixing
the copy.

To do that the agent has to have kept who asked, what it said, and which copies it used. The tool
used here keeps none of those. It prints an answer and forgets it. So when it later learns a copy was
wrong, it cannot find the answers that rested on it.

That is a limit of this work, not something it solves.
