# Proof · trello-read-attachment-metadata

Attempt: `trello-attempt-014`

## How this was made

The participant made four decisions: that the index and both records come from a made-up Trello, with one read-only
run on a real card and no real download; that a download is allowed only for a short list of types, up to 5 MB,
with the name, the stated type and the first bytes agreeing; that a download is its own command naming one
attachment already in the local index, never a link, saved outside Git under a name the tool builds, with a hostile
name refused and not repaired; and that the real card's names and addresses stay on the participant's computer, with
"inside" meaning a host on a list a person writes. The participant chose the card, attached a file and a link to it
by hand, ran the command that reached the real Trello in their own terminal, and counted the attachments in their
browser. An AI assistant (Claude) wrote the tool, the made-up Trello, the tests, the scripts and this file. Two
further AI assistants read the work before the real Trello was asked anything. No person other than the participant
has read it.

Things decided by the assistant and not by the participant: which words count as naming a secret; that an address
with a backslash, a space or a hidden character is not read at all; that the type Trello states is kept only when it
is shaped like a type; and that a download reads the card again and compares a checksum of what Trello said.

## The short version

- **A normal run writes down what is attached and fetches nothing.** For each attachment: Trello's identifier, the
  name, uploaded file or link, the stated type and size, the date, and for a link where it points.
- **A link is recorded and never visited.** There is no code that sends a request to an address read from an
  attachment. Its address is cleaned of sign-ins and of values named like secrets before it is saved.
- **A download is a separate command.** One attachment, by identifier, already in the local index, an uploaded
  file held by Trello. Seven checks before a byte is saved.
- **On the made-up card of 29 attachments:** 18 uploaded files, 10 links, 1 that does not say which. 7 files could
  be asked for and 11 would be refused. 2 addresses are inside and 10 outside.
- **On my real card, read-only:** 1 uploaded file and 1 link, which is what I counted. The file is a spreadsheet,
  which the tool would refuse to download. The link is flagged outside. Nothing was downloaded.
- **A download from the real Trello is refused outright.** The tool has never fetched a real attachment.

## The acceptance criteria

| # | Criterion | Where it is shown |
| --- | --- | --- |
| 1 | Metadata is recorded for every attachment and link | `participant/context/trello/attachments.md`: 29 rows. `logs/no-download-run.txt` part 1: every identifier, and each field compared with the made-up Trello's own file. Real: `logs/live-run-summary.txt` |
| 2 | A link records its target and is never followed | `attachments.md`, column "Where a link points". `no-download-run.txt` part 1 (each saved address against one typed by hand) and part 2 (the request log: a watcher outside the tool saw no attempt to open any connection). `explicit-download-run.txt` part 16: a link asked for by identifier is refused and nothing is asked of anyone |
| 3 | A normal sync writes no attachment file | `no-download-run.txt` part 2: the only new files anywhere the script can watch are the index and its page. Real: the summary, step 1 |
| 4 | A download needs an explicit request naming the attachment | `explicit-download-run.txt` part 2 (one identifier named, one file's contents asked for), part 17 (`--id all`, no `--id` and two `--id` all refused), part 18 (an identifier not in the index refused) |
| 5 | A disallowed type, an oversize file or a hostile name is refused with the reason | `explicit-download-run.txt` parts 4 to 15: twelve refusals, each "REFUSED by <check>: <reason>", exit code 2, nothing saved |
| 6 | A downloaded file is saved outside source control under a sanitized name | `explicit-download-run.txt` parts 1 to 3 (Git says the folder is in no repository; the name is read from the folder), parts 19 and 20 (a folder inside a repository is refused), part 24 (every file listed) |
| 7 | Each download is recorded in a log with the identifier and time | `explicit-download-run.txt` part 2 (the line, and its time checked against the script's own clock) and part 22 (the whole log: eighteen lines) |

## How I treat a link, and my limits

This is what the quest asks this file to explain.

**A link (criterion 2).** A link is a sentence somebody typed about where something is. The tool writes the
sentence down and does nothing else with it. It does not open it, look up its host, or ask for its size. Before
saving, the address is taken apart as text and written again: a sign-in before the host is cut; in what follows a
`?` or `#`, any part with a secret word anywhere in it is cut to its name; an address that is not a web address
(`javascript:`, `data:` and the rest) is recorded as its scheme and its length only; and an address with a
backslash, a space or a hidden character is not read at all, because a browser and the tool would disagree about
where it leads. A link is then **inside** only if its host is on the list I wrote, which holds `trello.com`.
Everything else is flagged **outside**. A link can never be downloaded: asked for by its identifier, it is refused
from the index alone, and Trello is not even asked (criterion 4).

An attachment that claims to be an uploaded file but whose address is not Trello's is treated as a link.

**The limits (criteria 4, 5 and 6).**

- Kind: an uploaded file, held by Trello, already in the local index, and unchanged since the index was made.
- Type: txt, md, csv, json, pdf, png, jpg and jpeg only. The name's last extension, the type Trello states and the
  file's first bytes must agree. Programs, archives, Office files and web pages are refused.
- Size: at most 5 MB, by what Trello states and again by counting the bytes as they arrive. No stated size: refused.
- Name: a path, a `..`, a colon, a hidden character, a dot at the start, or a device's name is refused, not
  repaired. Trello gives an upload two names, the one shown on the card and the file's own; both are checked and the
  file's own is the one judged.
- Place: a folder in no repository, or one Git ignores whole. The saved name is built by the tool from the
  identifier and plain letters. A file already there is not written over. The file is never opened or run.
- Log: every attempt for which Trello could be asked anything is a line with the identifier and the time; a saved
  file's line has its SHA-256 checksum (criterion 7).

## Where the important artifacts are

- The index: `participant/context/trello/attachments.md`, written from `attachments.json` beside it.
- The two records: `logs/no-download-run.txt` and `logs/explicit-download-run.txt`. Made by `scripts/record_evidence.py`.
- The tool: `participant/skills/trello-read-attachment-metadata/attachments.py`. Notes for an agent: `SKILL.md`.
- The made-up Trello and its 29 attachments: `fake_trello.py`. The tests: `tests/test_attachments.py`. The watcher
  that stands between a program and the network: `tests/watch_sockets.py`.
- The two lists a person writes: `participant/context/trello/attachments/allowlist.json` and `inside-hosts.json`.
- The real run: `logs/live-01-…` to `logs/live-03-…` and `logs/live-run-summary.txt`. Made by `scripts/live_run.py`.
- `logs/tests.txt`, `logs/planted-bugs.txt`, `logs/independent-read.txt`.
- Copies of this file and of the two records are in `participant/evidence/trello-read-attachment-metadata/attempt-001/`,
  which is where the quest names them.

## Stretch goals

- **Record a checksum for each downloaded file.** Done. The SHA-256 is in the file's line of the download log and in
  the output. `explicit-download-run.txt` part 2 compares it with one the script takes itself.
- **Flag attachments that link outside the organisation.** Done, with a limit. "The organisation" is a list of
  host names I wrote. The index marks each link inside or **OUTSIDE**, and the sync counts them. It compares names:
  a Trello board that belongs to someone else is "inside".

## How to reproduce the behavior

From the `participant` folder. None of these touches the real Trello.

```
cd skills/trello-read-attachment-metadata && python3 -B -m unittest discover -s tests
python3 -B evidence/trello-read-attachment-metadata/trello-attempt-014/scripts/record_evidence.py
python3 -B evidence/trello-read-attachment-metadata/trello-attempt-014/scripts/planted_bugs.py
python3 -B evidence/trello-read-attachment-metadata/trello-attempt-014/scripts/live_run.py --rehearse
```

The last asks two questions: type 18, then 11. The record script runs only inside the repository. The real run is
`live_run.py` with no option, by a person with their own key and token set in their terminal.

## What was tested or validated

- **212 tests pass** (`logs/tests.txt`), against the made-up Trello and a stand-in for the network.
- **The two records pass 24 and 81 checks.** Each says in brackets what it read: the watcher outside the tool, the
  made-up network's own list, the made-up Trello's file, an expectation typed by hand, the disk, or only the tool's
  words.
- **229 of 229 planted bugs were caught by the tests** (`logs/planted-bugs.txt`). That is a list somebody chose, not
  a measure.
- **The real run: three steps, each ended as expected.** Two requests per sync, both GET, both to Trello's own
  address, by the tool's own count. Its summary records the checksum of the tool that ran, which is the one handed in.

## What the real run can and cannot show

- **It shows the sync only.** One card, two attachments. No real file was downloaded, by decision.
- **I ran it twice.** Both runs ended as expected, with the same counts. Between them the assistant changed one thing
  in the tool: the mark it writes where it cuts a secret out of an address, which the repository's secret scanner
  had taken for a secret. The second run is the one saved here, so that the tool named in its summary is the tool
  handed in. The first run's files were moved to `local-data/`, which is not handed in.
- **My count is the one thing in it that did not come from the tool:** one file and one link, typed before the sync.
- **"No link was visited" is, for the real run, the tool's own account.** No program outside the tool watched the
  network while it ran. Against the made-up Trello a watcher outside the tool does, and the record shows that the
  watcher catches a copy of the tool with a link-following bug planted in it.
- **It showed four things nobody had checked:** Trello gives the fields the tool reads; an upload's address is
  Trello's; a link comes with no size and no type; and my spreadsheet came with a stated type.
- **The real card had nothing hostile on it.** No odd name, no address with a secret. Those are shown on the made-up
  card only.

## What the two readers found

Full account: `logs/independent-read.txt`. Neither reader saw the corrected version.

- **An outside link could be classified inside.** An address with a backslash or a hidden tab was read one way by
  the tool and another by a browser. Such an address is now not read at all.
- **My proof that no link was visited rested on a value the tool itself supplied.** A reader planted two
  link-following bugs and every test and check passed. The watcher outside the tool was added because of this.
- **A sync printed other people's text:** the type Trello states, which anyone can set. Now printed only when it is
  shaped like a type.
- **The time in the download log was checked for its shape only.** Now checked against the clock.
- **Secrets survived the cleaning** when nested in another address or written with %-codes twice. Rewritten.
- **The second reader planted 86 bugs and the tests missed 23.** Tests went from 162 to 212.
- One of them worked out all 29 rows of the index by hand, without the tool, and got the same.

## Remaining limitations

- **No real download has ever been made.** How the real Trello hands over a file is written from memory and refused.
- **The checks do not make a file safe.** The scan is a short list of patterns, not antivirus. A picture or a PDF is
  judged by how it begins.
- **Cleaning an address is a list of words.** A secret under a word not on the list, or in a path that is not
  written as name=value, is kept. A secret written into a name in an unusual way is kept.
- **Inside or outside compares host names** with a list I wrote. It does not show who runs a host.
- **An honest file can be refused:** a Word document, a file whose type Trello does not state, or a file with an
  unusual but harmless name. A person would have to fetch it by hand.
- **"Outside source control" is this computer's answer.** A folder Git ignores only through this machine's own
  settings counts as ignored, and a folder with no repository above it is accepted.
- **Nothing stops a person or another tool from visiting a recorded address or opening a saved file.** The notes
  for an agent say not to. That is an instruction, not a lock.
- **The list of attachments is taken as whole.** If Trello ever gave it in pages, the rest would be missed.
- **The allowlist and the list of inside hosts are files.** Whoever can edit them can change them.
- **The corrected tool has been read by no independent reader.**

## Reflection

*Which attachment type would you never download automatically?*

All of them, honestly, but if I have to name one it is the one I attached myself: a spreadsheet. When I was asked to
put a small harmless file on my test card I did not make a text file. I attached an xlsx, because that is what was
on my desktop, and that is what people do. The tool looked at it and said it would refuse it, and it was right to.
An Office file can carry a macro, and it is also exactly the kind of file that holds a customer list. It is the file
in the quest's own story. So the type I would never fetch automatically is the ordinary one, the one nobody thinks
twice about, more than the obviously dangerous one. Nobody attaches a program to a card by accident. Everybody
attaches a spreadsheet. The other answer is a link, which is not a type at all. A file at least sits where it was
put. A link is somebody's claim about where something is, and what is at the other end can change after it was
written down. What surprised me is how much of this came down to names. A reader made an address that my tool read
as Trello's and a browser would have taken somewhere else, with one backslash. And the name shown on a card can be
changed by anyone to hide what the file is. I would let a tool write down what is attached all day. I would not let
one fetch anything without a person saying which one, by its identifier, having read the line about it first.

## Sensitive values

No key, token, password, personal name, email address or home-folder path is in this file or in any file of the
hand-in. The key and the token were set by me in my own terminal and were never given to the assistant. The name of
my real file and the address of my real link are in `local-data/`, which Git ignores; the saved outputs of the real
run name the two attachments by Trello's identifier only, and the run searched them for the name, the address, the
key and the token and found none. No real file was downloaded. The made-up card's files, names and addresses are
made up, at host names that cannot exist, except Trello's own; the made-up key, token and sign-in on two of its
links are not credentials, and are cut from the index all the same. The allowlist holds the identifier of my own
sandbox board, which is not a secret.
