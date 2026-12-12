# Notes on the mimic

"I" is the participant. "The assistant" is the AI coding assistant that worked with me. Everything in the
catalog and the requests is made up.

## 1. Why a title-only search would have missed it

The existing item is `WRK-204`, "Spreadsheet download for guest data". The mimic, `REQ-1`, is titled "CSV
export of attendee lists". Every important word is different, and they mean the same thing.

From `logs/mimic-run.txt`:

      1. A SEARCH OF TITLES ALONE, words as written:
           most title words shared with any item: 0
           -> finds nothing. The request would be created as new work.

The approved search from my earlier quest reads descriptions too, and it also let the mimic through. It
compares words as written, and found 21% of them shared where it needs 50%. It called the two items related,
as different work in the same place.

## 2. Which signals caught it

Two additions in front of the approved search. A glossary that says which words mean the same thing here.
And a rule that two items naming different actions are never duplicates.

For the mimic, the description did the work, and only because of the glossary. Ten word pairs were treated
as the same: attendee and guest, conference and event, CSV and spreadsheet, export and download, host and
organiser among them. With those, the descriptions shared 52% of their words. The component, registration,
was the same too, and both items named the same action, download. So it was called a duplicate, linked to
`WRK-204`, and nothing was created.

It was close. The bar is 50% and the mimic reached 52%. The assistant wrote the glossary first and the mimic
second, and changed neither afterwards. But one author wrote both, which part 4 shows matters a great deal.

## 3. The false match we tried to avoid

`REQ-2`, "Bulk upload of attendees from Excel". It is about the same data, in the same place, with nearly
the same fields, and after the glossary its description shares 55% of its words with `WRK-204`. That is more
than the mimic did.

Is it a duplicate? No, upload is the opposite of download. One puts guests in and the other gets them out.

The action rule is what kept them apart. From `logs/mimic-run.txt`:

         The action rule held this back: without it, this pair would have been called a DUPLICATE.

So the request was created and labelled related to `WRK-204`, not linked as a duplicate of it.

## 4. What the blind test showed

The assistant wrote both the glossary and the three requests above. To test the glossary fairly, a separate
assistant session was given the catalog alone and wrote seven more requests: four mimics, two near-misses and
one new. The record is `logs/blind-run.txt`, and which request is which is in `blind-answers.md`.

Before the run I predicted the process would catch two of the four mimics. The assistant predicted one or
two. It caught none.

- **None of the four blind mimics was called a duplicate.** Their descriptions matched at 38%, 13%, 18% and
  11%. A different writer used different words from the ones the glossary's author had thought of.
- **All four were labelled related to the right item,** and a new item was created each time. So the
  duplicate would not have been built unknowingly. It would still have been filed as new work.
- **Component and label did that, not the glossary.** The approved search with no glossary gave the same
  seven answers.
- **A mimic and a near-miss now look the same.** Six of the seven requests came out "related".
- **One near-miss was related to the wrong item.** `BR-7` was written as a near-miss of `WRK-204` and was
  linked to `WRK-212`, which shares its component and a label.
- **The action rule misfired once.** On `BR-5`, a true mimic, the request asks the scanner to "upload" what
  it has read, and the catalog item says "send". The glossary lists those as different actions. Here they are
  the same.

We did not add the missed words to the glossary and run again. I would not know the source of truth for
those entries: they should be reviewed by a person who knows the business. And the assistant's point: the
same seven requests run a second time would only show that the glossary had been taught the answers.
