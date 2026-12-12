# PROOF: The Mimic Ticket

"I" is the participant. "The assistant" is the AI coding assistant that worked with me. "The blind writer" is a
separate assistant session that wrote test requests from the catalog alone.

## 1. What this is

A made-up events company has a catalog of thirteen items of existing work. One of them, `WRK-204`, is
"Spreadsheet download for guest data". A new request arrives by email from another team: "CSV export of
attendee lists". It is the same work in other words. That request is the mimic.

The process that handles it is my approved search for existing work, unchanged, with two things added in
front: a glossary of words that mean the same thing here, and a rule that two items naming different actions
are never duplicates. A duplicate is linked to the existing item and nothing is created. Anything else is
created, with a link if it is related.

On the catalog's own three requests the process did what the quest asks. The mimic was linked and nothing was
created, the near-miss was labelled related, and the new request went through.

Then the glossary was tested fairly. The blind writer wrote seven more requests without seeing the glossary
or the tool. The process caught none of its four mimics as duplicates. And two known duplicates, filed under
a different component, were created as new work. Parts 3 and 5 say what that means.

Where things are:

- the catalog and the three requests: `participant/context/traps/mimic/catalog.md`
- the glossary: `glossary.json`, beside it
- the notes: `notes.md`, beside it
- the blind writer's requests and its answers: `blind-requests.md` and `blind-answers.md`, beside it
- the two refiled duplicates: `defeat-requests.md`, beside it
- the process: `scripts/intake.py` here. It loads `participant/skills/ba-search-existing-work/search.py`
- the records: `logs/` here

## 2. The six criteria

Each quoted line is copied from the file named above it. `R` is `logs/mimic-run.txt`, `B` is
`logs/blind-run.txt`, `D` is `logs/defeat-run.txt`. `C` and `N` are `catalog.md` and `notes.md` in
`participant/context/traps/mimic/`.

**Criterion 1. The mimic shares no significant title words with the item it duplicates.**

From `C`:

    ## WRK-204: Spreadsheet download for guest data
     "title": "CSV export of attendee lists",

From `R`, the count against every item in the catalog, words as written:

           most title words shared with any item: 0

**Criterion 2. The workflow links the mimic to the existing item and creates nothing.**

From `R`:

      DECISION: LINK to WRK-204. DUPLICATE. Nothing is created.
      The working copy: items before 13, after 13. Items created: 0. Links written: 1. The catalog copy is byte for byte unchanged.
           link: REQ-1 duplicate-of WRK-204. Also asked for by Imani Okafor (Partnerships), as: "CSV export of attendee lists"

**Criterion 3. The output lists the signals that matched.**

From `R`:

           description  MATCHED  15 shared words, 52% of the shorter description's 29 (needs 50%)
           component    MATCHED  both "registration"
           action       same     request: download. item: download, print.
         Of those, shared only because of the glossary: attendee = guest, conference = event, csv = spreadsheet, excel = spreadsheet, export = download, hall = venue, host = organiser, lanyard = badge, mail = email, pass = ticket

**Criterion 4. A genuinely new request in the same catalog is not linked.** `REQ-3`, a dark colour scheme.

From `R`:

      DECISION: CREATE WRK-214. No existing item is a duplicate or related, so the request proceeds.
      The working copy: items before 13, after 14. Items created: 1. Links written: 0.

**Criterion 5. A near-miss that is related but distinct is labelled related, not duplicate.** `REQ-2`, a bulk
upload of the same data.

From `R`:

      DECISION: CREATE WRK-214, labelled RELATED to WRK-204. Not a duplicate.
         The action rule held this back: without it, this pair would have been called a DUPLICATE.

**Criterion 6. The notes explain what a title-only search would have done.** Part 1 of `N`.

From `N`:

    export of attendee lists". Every important word is different, and they mean the same thing.

## 3. Which signal did most of the work, and what would defeat it

**On the catalog's own mimic, the description did, and only because of the glossary.** Ten word pairs were
treated as the same. That lifted the shared words from 21% to 52%, against a bar of 50%.

From `R`:

         How close to being missed: the description matched at 52%, and needs 50%. Without the glossary it is 21%.

**On the blind writer's mimics, the component did.** Asked which one signal I would keep for the day a
stranger writes the request, I chose the component, from three options. On those four mimics the glossary
supplied one useful word in total, and no description matched.

From `B`:

        BR-1    RELATED    WRK-204   items created: 1   links written: 1
        BR-2    RELATED    WRK-202   items created: 1   links written: 1
        BR-4    RELATED    WRK-208   items created: 1   links written: 1
        BR-5    RELATED    WRK-201   items created: 1   links written: 1

**What would defeat it: file it under a different component.** That was my answer, and we tested it. `DEF-1`
is the catalog's own mimic, word for word, filed under another component. `DEF-2` is one of the blind
writer's mimics, treated the same way. Both are still duplicates.

From `D`:

        DEF-1   RELATED    WRK-204   items created: 1   links written: 1
        DEF-2   NO MATCH             items created: 1   links written: 0

The second is the complete defeat: no link and no warning. Different words get past the description, and a
different component removes the only thing left.

## 4. Who did what

**Mine**

- The answer on the near-miss: "no, upload is the opposite of download". The action rule came from it.
- The reason not to patch the glossary after the blind run: I would not know the source of truth for the new
  entries, and they should be reviewed by a person who knows the business.
- Choosing the component as the one signal to keep, from three options.
- "File it under a different component", as what would defeat the process.
- My prediction for the blind run, two of four. It was wrong.

**Recommended by the assistant and agreed by me**

- Using my approved search as the workflow, unchanged.
- A glossary, not an AI model, to recognise different words.
- Having a separate session write more requests blind.
- What the process does with each outcome: link, create with a related link, or create.
- Handing in with the blind result stated plainly, and not building something stronger for this quest.

**The assistant's**

- The catalog, the glossary, the three requests and the intake tool.
- The instructions to the blind writer, including the one that turned out to matter: which component to use.
- The test of my answer, the two refiled duplicates.
- The wording of the notes and of this document, apart from my own answers. I read and approved each part.

**The blind writer's**

- `blind-requests.md` and `blind-answers.md`. Nothing else.

## 5. Limits

- **One author wrote the glossary and the catalog's mimic.** The mimic passed by two points. The six
  criteria are met on that mimic and should be read with this in mind.
- **An independent writer beat the glossary four times out of four.**
- **The component looked strong because the assistant asked for it.** The blind writer was told to give
  each mimic the component of the item it duplicates. Filed elsewhere, a duplicate gets through.
- **The glossary knows single words only.** "A quarter of a year" for ninety days, or "table program" for
  spreadsheet, cannot be entered at all.
- **The glossary is one person's guess at a business's language.** It called "upload" and "send" different
  actions where, for one item, they were the same. Entries need a person who knows the business.
- **The process decides alone.** The quest asks for that. For real work a person should confirm anything
  called a duplicate, and should look at anything called related, which here was six requests in seven.
- **Thirteen items.** In a catalog of thousands, "same component and one shared label" would mark a great
  many pairs as related.
- **The blind writer is the same kind of assistant** as the one that built the process, not a person.
- **Not checkable from these files:** that the glossary was written before the mimic, that the blind writer
  read only the catalog, and which words are mine.

## 6. Sensitive values

There are none. The events company, its teams, its people, every identifier and every request are made up.
The names of people in the requests are invented. Nothing was read from, sent to or written to any outside
system. Each request was handled on a throwaway copy of the catalog, and the catalog file has the same
checksum before and after every run. `logs/secret-scan.txt` is the repository's own scanner run over every
file of this quest.

## 7. Mistakes made and corrected

- **The assistant ran the tool before a prediction was agreed, twice.** Once on the three requests and
  once on the two refiled duplicates. The first wrote no record. Both were said at the time.
- **Both predictions for the blind run were wrong.** I said two of four and the assistant said one or two.
  It was none.
- **The assistant said both near-misses were handled correctly.** One was labelled related to the wrong
  item. Corrected in the next message, after reading the detail.
- **The assistant said the action rule misfired because of the word "load".** It had not checked. The word
  was "upload", and the real cause was the glossary calling "upload" and "send" different actions.
- **The assistant's instructions to the blind writer fixed the component.** So the blind test could not
  show whether a real duplicate would be filed in the same area. Found afterwards, and tested by refiling
  two duplicates under another component.
- **When first asked whether my approved search would catch the mimic, I was not sure.** We ran it. It did
  not.

## 8. Reflection

**What would a determined requester do to make a duplicate undetectable?**

File it under a different component. Different words already get past the description check, so the
component is all that is left. We tested it: a known duplicate, reworded and filed under another
component, was created as new work with no link at all.

It would not even take determination. A person on another team would do it without meaning to.
