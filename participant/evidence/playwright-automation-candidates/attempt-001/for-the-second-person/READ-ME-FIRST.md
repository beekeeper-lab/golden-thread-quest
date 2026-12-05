# A favour: decide some test ideas, on your own

Thank you for doing this. Six ideas take about 20 minutes, all eighteen about an hour. Nothing here is
confidential: the shop is made up, so there is nothing you need to know beyond what is written here.

## What this is

Someone has decided, for eighteen test ideas, whether each should be **automated** (a program does the check),
**kept manual** (a person does it), or **dropped** (nobody does it), using a written set of rules. The question is
whether another person, using the same rules and the same facts, reaches the same decisions. You are that person.

**Please work alone.** Do not ask how the ideas were decided before, do not ask an AI assistant to help, and do not
look at any file except `packet.md` and `my-answers.txt`. If you have already seen the decisions, say so in your
answers file.

## What to do

1. Open `packet.md`. The first half is the rules: five things to judge about an idea, each with three levels, and
   then six steps. The second half is the eighteen ideas, each with eight facts.
2. **Pick at least six ideas, any six you like. All eighteen is better if you have the time.**
3. For each idea you pick, go down the six steps of the rule in order. The first step that applies gives the
   decision. To know whether a step applies you will need to judge the level it asks about, from the idea's facts.
4. Step 2 asks whether an idea is a duplicate. If the idea's "Overlaps with" names other ideas, read those and ask:
   between them, would they catch every fault this idea would catch? Only if yes does step 2 apply.
5. Write your answer in `my-answers.txt`, replacing the question marks on that idea's line. Leave the lines of ideas
   you did not do as they are.

A finished line looks like this, though these values are made up:

```
C-01 | F3 S2 V1 J3 C2 | 6 | automate
```

That is: the idea; its five levels; the number of the step that decided it; and the decision, which is one of
automate, manual, drop. **If you did not need a level, or could not pick one, write a dash for it**, like `F- S- V1 J- C-`.

Follow the rules as they are written, even where you would personally decide otherwise. "I could not tell" is a
fair result: say so in a note.

## A few words explained

These are an addition for you. They are not part of the rules.

- **Function:** a small piece of the shop's program with one job.
- **Request:** a message sent to the shop's computer (its "server") asking it to do something.
- **Page:** what a customer sees in their browser.
- **Sprint:** two weeks of work on the shop.
- **Label:** the name beside an amount on a page, such as "Total".
- **The demo:** the made-up shop itself.
- **Screen reader:** software that reads a page aloud for someone who cannot see it.

## And if you disagree with the rules

Please say so. Under your lines, on lines that begin with `#`, write anything you found unclear and any idea you
would have decided differently yourself. Those notes are as useful as the answers.

At the top of `my-answers.txt`, say who you are **by role only** (for example "a family member, not a tester" or "a
colleague, a developer"). Please do not put your name in the file.
