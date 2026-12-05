# When an example earns its place

These are the rules for adding Given/When/Then examples to a story's numbered rules. They go with
`story-with-examples.md`, and the two worked cases below come from writing it. Everything in both files is
made up.

## The rule comes first

A rule is written in plain words, numbered, and complete without its examples. A business reader must be able
to stop reading at the heading "Examples" and know every rule.

If writing an example turns up a question the rule does not answer, the answer goes into the rule first, in
words. Then the example shows it. An example that settles something the rule does not say has started to
replace the rule.

## An example is worth adding when it shows one of three things

| Kind | What it shows | From the story |
|---|---|---|
| value | what the rule gives with exact numbers, where the words leave a reader to work it out | 3.1: renewed 2 days early, still due on 12 April |
| boundary | the last case on the allowed side of an edge | 1.1: the fifth book is allowed |
| failure | a case the rule refuses, or the first case on the wrong side of an edge | 2.2: 23 March is 1 day late |

Every example carries a line that starts with `Shows:`, then one of the three kinds, then a sentence saying
what it makes clear. **The sentence must name something a careful reader could get wrong from the rule's
words alone.** A sentence that only says the rule again, where nobody would misread the rule, is true and is
still not enough: if that is all there is to write, the example is not worth adding.

The test is not "something the rule does not say". By the section above, the rule says everything; an
example may show only what is already in it. The test is whether the rule's words are easy to get wrong.
"At most 5" and "more than 10.00" are: a builder is most often one off at a limit, so examples 1.1 and 4.1
pin those edges. "Refused in full" and "overdue from the day after" are: both were added to a rule because
a reader had to ask, so examples 1.2 and 3.2 show them. "Once" is not: nobody misreads it. Where that line
falls is a judgement, and two careful people may draw it differently.

Start with the example you would be embarrassed to find missing, not the easy one. In the story that was
example 1.2: a member with 4 books asks for 2. The rule said "at most 5" and did not say whether 1 book is
lent or none. The rule was changed to say "refused in full", and the example was added to show it. A second
one was found by a reader, not by the author: may a loan that is already overdue be renewed? Rule 3 was
changed to say no, and example 3.2 was added. A later reader asked when a loan becomes overdue: only the
example said. Rule 3 was given the sentence "A loan is overdue from the day after its due date", and example
3.2 became a table of the two sides of that edge, 22 March and 23 March.

## An example is removed when it only repeats the rule

Worked case 1, removed from rule 2 ("A loan lasts 21 days"):

```
Given a member borrows a book
When 21 days pass
Then the loan ends
```

It says the rule again in three lines. It has no date, so it cannot show which day is the last one on time.

Worked case 2, removed from rule 3 ("A loan may be renewed once"):

```
Given a loan has been renewed 1 time
When the member asks to renew it
Then the renewal is refused
```

This one has a number and still only repeats: "once" and "renewed 1 time, refused" say the same thing. It
stayed in the story until a reader pointed it out, because its `Shows:` line, "Once means a second renewal is
refused", was a true sentence. That is why the test above asks for more than a true sentence. An example for
"unless another member has reserved the book" (1 reservation, renewal refused) was removed for the same
reason.

## An example is removed when a sharper one covers the same ground

Worked case 3, removed from rule 1 ("at most 5 books"), in two steps:

```
Given a member has 7 books on loan
When the member asks to borrow 1 more book
Then the loan is refused
```

It shows a refusal far past the edge, and it raises a question it does not answer: how did the member come to
have 7? It was dropped for the same refusal exactly at the edge:

```
Given a member has 5 books on loan
When the member asks to borrow 1 more book
Then the loan is refused
```

That one was dropped in turn. Example 1.2 (4 books, asks for 2) shows the same refusal at the same total of
6, and one thing more: that no part of the request is lent. When two examples for one rule show the same
thing, the one that shows more is kept; if neither shows more, the one nearest the edge.

## The form of an example

What every example takes for granted is said once, under the story's "Examples" heading, and not as an
`And` line in each example: here, no fines and no reservation. An example that needs another rule's condition
to differ says so in its own `Given` or `And`.

- A heading `### Example 1.2 (for rule 1)`. The first number is the rule; the two must agree.
- The `Shows:` line.
- A block of steps: one or more lines that set the scene (`Given`, then `And`), exactly one `When` line,
  exactly one `Then` line. No `And` after `When` or `Then`: two actions or two outcomes are two examples.
- At least one concrete value: a number, or words in double quotes. Quotes around a stand-in do not make it
  a value: "placeholder" is on the list below.
- No vague word in any step or table cell. The list:

```
some, a few, few, several, many, a lot, lots, a couple, various, numerous, multiple, a number of, enough,
plenty, too many, too much, recently, soon, eventually, a while, about, around, approximately, roughly,
nearly, almost, etc, and so on, large, small, valid, invalid, appropriate, reasonable, normal, normally,
usual, usually, typical, typically, placeholder, tbd, tbc, todo, n, x, xx, xxx
```

  A word on the list is refused wherever it stands in a step, even where it would do no harm ("asks about a
  book"). Say it another way.

## A table of cases

When several cases differ only in their values, write the steps once with names in angle brackets, and put
the values in a table under the block. Each row is one case. Example 4.1 does this for fines of 10.00 and
10.01, and example 3.2 for renewing on 22 March and on 23 March.

A table is used when the rows differ only in a value that is given. Two cases stay two examples when each
makes the reader work something out: in 2.1 the due date (1 March and 21 days), in 2.2 the count of late
days. So 2.1 is a boundary that also shows a value; it carries the kind of the edge it sits on. Examples 2.1
and 2.2 could have been one table, and that would not be wrong.

- Every name in angle brackets has a column, and every column is used in the steps.
- No cell is empty or holds a vague word, and every row holds a concrete value.
- A table is for one edge seen from both sides, and its kind is `boundary`. It is not a place to collect
  every case anyone thought of. Example 4.1 first had a third row, a fine of 9.99, allowed. It showed nothing
  the row for 10.00 does not, and 10.00 is the edge, so the row was removed.

## What a check can and cannot do

A program can check the form: that every rule has an example, every example names a rule that exists, the
steps have one `When` and one `Then`, there is a concrete value, and no listed vague word.

A program cannot tell whether an example only repeats its rule, whether a `Shows:` line is true or says more
than the rule, whether one `Then` line hides two outcomes, or whether a vague word nobody listed has slipped
in. A person reads for those. In this story it took two readers to find three examples (worked case 2, the
reservation example, and the 5-book example of worked case 3) and one table row (9.99) that the program had
passed, and a third to find a meaning that only an example settled.
