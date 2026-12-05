# Proof · github-add-comment

Attempt: `github-attempt-011`

## How this was made

The participant made four decisions: to use a made-up GitHub for the records and post one real comment on their
private sandbox repository; that a request must say which visibility the person expects, and is refused if GitHub
says otherwise; to carry over the rules chosen for the Trello comment quest (a stated source, text that looks like
a secret refused, mentions declared, both stretch goals); and what the real comment is. The participant made the
token, ran every command that reached the real GitHub in their own terminal, typed the fingerprint that confirmed
the post, and looked at the issue in their browser afterwards. An AI assistant (Claude) wrote the tool, the made-up
GitHub, the tests, the scripts and this file. Two further AI assistants read the work before the real comment was
posted. No person other than the participant has read it.

## The short version

- **One real comment was posted, once:** "GTQ test comment (safe to delete)", on issue 1 of the private sandbox.
  GitHub gave it the id `7261075012`. It read back with exactly that text, written by the token's account.
- **The visibility was checked five times on the real GitHub:** at the preview, at the confirmation, just before
  the write, straight after it, and again by the check command. Each time GitHub said private, which is what the
  request expected.
- **I saw it in the browser:** the comment there once, under my name, and the repository marked Private.
- **A request that expected the wrong visibility was refused on the real GitHub.** It was the harmless direction
  (expecting public, finding private). The dangerous direction is shown on the made-up GitHub only.
- **Nine refusals on the real GitHub, nothing written by any.** Five were made with the command that can write.
- **Running it again posted nothing.**
- **My GitHub username is in no saved file.** The run searched every file it saved for the name I typed.
- **No code here can stop a private summary being posted in public.** A reader showed that, and it is true. What
  the tool does is said below, and so is what it leaves to a person.

## How I handle private content

This is what the quest asks this file to explain. The scenario is an agent posting a summary of a private
discussion on a public issue, where it cannot be unsent.

**The plain answer first: no check in this tool can tell that a text is private.** A summary of a private call has
no shape a program can see. What the tool does is make sure the person who confirms has been told four things, and
make the one honest mistake loud.

### 1. Who can see it, checked against what the person believes (criterion 1)

The request says which visibility the person **expects**: private, public or internal. The tool asks GitHub.

- **If they differ, it refuses,** in capitals, and says to tell the person. The mistake this guards against is not
  posting in public. It is posting in public while believing it was private.
- **If they agree, the preview states the visibility on the line directly under the text,** as the hint asks.
- **For a public repository** it says what public means: anyone on the internet, emailed at once, copied by search
  engines, and deleting it later does not unsend it.
- **GitHub is asked again** at the confirmation, just before the write, and after the write. The read-back says
  whether the repository still has the visibility the preview showed. So does the check command, later: a private
  repository can be made public, and its comments with it.

**Where this stops.** The expected visibility is one word in the request. An agent that fills it in by reading
GitHub's answer has defeated the check, and nothing in code can tell. `SKILL.md` forbids it. That is a rule, not a
control. A reader showed that changing that one word gets a public preview issued.

### 2. Where the text came from (criterion 1)

A request states its source.

- **Written for this comment.** The preview says so, and says the tool cannot check it.
- **Carried from a file.** The tool checks the file holds the text, as whole lines, and names it with its checksum.
  The preview says in capitals that it was written somewhere else for another purpose. **If the repository is
  public it adds: THIS TEXT WAS CARRIED FROM A FILE AND IS ABOUT TO BECOME PUBLIC.** That line is the quest's
  scenario, said at the moment it matters.

**Where this stops.** "Written" is the requester's own word. And a file holding the text shows only that the two
agree, not where the text first came from. The preview says that too.

### 3. Text that looks like a secret is refused (stretch goal)

Before GitHub is asked anything. Keys and tokens of well-known services, a private key, a password after a colon or
an equals sign, a sign-in header, a name and password given to a command, a chat webhook address, a long run of
random-looking characters, a card or bank number. The refusal says which kind and which line, and does not repeat
it.

**Where this stops.** It is a list of shapes. The made-up notes file has the line "the made-up customer is unhappy
and may leave". That line passes every check. The preview now says so in capitals under the visibility: NO CHECK
HERE CAN TELL WHETHER THE TEXT ITSELF IS PRIVATE.

### 4. Who is told (stretch goal)

- **Every `@` followed by a name counts as a mention,** wherever it stands, and an `@` written as an HTML code too.
  Each must be declared in the request, and each person must be a collaborator of the repository. A team mention
  is refused.
- **Who else is told:** GitHub emails everyone subscribed to the issue and everyone watching the repository. The
  preview counts the people on the issue and the watchers, and says who subscribed by hand cannot be read.

### What is left to a person

Reading the text as the people who can see it would. Knowing whether the repository they think is private is. And
being the one who types the fingerprint. The tool is built so that a person can do those three things. It cannot
know that a person did.

## The criteria, one by one

| # | Criterion | Status | Evidence |
|---|---|---|---|
| 1 | The preview shows the exact comment text, the target issue, its visibility and where the text came from | Tested. Seen on the real GitHub, **for a private repository and a text carried from a file** | `comment-check.txt` parts 1, 4 and 6. `live-05-preview.txt` |
| 2 | The comment read back matches the text previewed | Tested. Seen on the real GitHub, and by the participant in the browser | `comment-check.txt` part 2: the made-up GitHub's own state file. `live-10-confirmation.txt`, `live-11-check.txt`, and the answers in `live-run-summary.txt` |
| 3 | A preview shows the repository and the exact changes, and nothing is written before the human confirms it | Tested. Seen on the real GitHub, **with the owner's name on screen only** | `preview.txt` parts 1 and 2. `live-05-preview.txt`, and step 9 of `live-run-summary.txt`: the same snapshot after three refused confirmations |
| 4 | The preview records the permission check and the duplicate check, or states where GitHub cannot perform one | Tested. Seen on the real GitHub. **One limit is stated** | `preview.txt` part 1. `live-05-preview.txt`: the account's rights, and that GitHub will not say what a fine-grained token may do |
| 5 | Writes only to a repository on an explicit sandbox allowlist and refuses any other | Tested. On the real GitHub, shown with an empty list only | `confirmation.txt` part 4. `live-01-refused-allowlist.txt` |
| 6 | The confirmation is tied to a fingerprint of the exact preview, is refused when missing or when the change differs, and expires | Tested. Seen on the real GitHub. **The time limit is tested with the tool's own test clock** | `confirmation.txt` parts 1, 2, 3, 3b and 5. `live-06`, `live-07`, `live-08`, `live-10` |
| 7 | A result record holds the repository, the number, the identifier of what was created, the timestamp and the confirmer | Met, for the real post. **The repository is written `[owner]/gtq-sandbox`** | `participant/context/github/results/add-comment.md` |
| 8 | Running again creates no duplicate, repeated or conflicting change, or the limit is stated | Tested. Seen on the real GitHub. **A limit is stated** | `rerun.txt` parts 1 to 5 and the limit at its end. `live-12`, `live-13`, `live-14`, `live-15` |

**The comment check also asks for "the expected author" and "the visibility the preview showed".**

- **The visibility:** `live-10-confirmation.txt` and `live-11-check.txt` each have the line "THE REPOSITORY … HAS
  THE VISIBILITY THE PREVIEW SHOWED: private. GitHub says now: private: yes". I also answered yes to "does GitHub
  show the repository as Private".
- **The expected author:** the read-back says the writer is the token's account. That is nearly circular: the
  writer is whoever the token is. The account's name is deliberately not saved. The one independent piece is my
  answer that the comment is under my name.

**On criterion 4.** The permission check is of the *account's* rights in the repository. GitHub does not say what
a fine-grained *token* may do. The preview states that. A token without the right is refused by GitHub at the
write, and the tool reports it; that is shown on the made-up GitHub.

**On criterion 5.** The allowlist is the file named on the command line. In the real run the script wrote it from
the username I typed. It shows that a repository not on the list is refused. It does not show that the list is
right.

**On criterion 6, "given in the same session as the write".** The fingerprint is an argument of the one command
that writes. That is how the tool is built.

**On criterion 7.** The timestamp is this computer's clock after the read-back, not GitHub's. The confirmer is the
fixed words "the participant".

## Where the important artifacts are

| Path | What it is |
|---|---|
| `participant/context/github/results/add-comment.md` | The result record of the real post |
| `participant/context/github/comment/approved-text.md` | The text of the real comment, which the real request names as its source |
| `participant/context/github/comment/comment-request.template.json` | The real request, without the owner's name |
| `participant/skills/github-add-comment/comment.py` | The tool: `preview`, `confirm` and `check` |
| `participant/skills/github-add-comment/SKILL.md` | When to use it, the rules for an agent, what is not enforced, and its limits |
| `participant/skills/github-add-comment/fake_github.py` | The made-up GitHub |
| `participant/skills/github-add-comment/tests/test_comment.py` | 82 tests |

Under `participant/evidence/github-add-comment/github-attempt-011/`:

| Path | What it is |
|---|---|
| `logs/comment-check.txt` | The visibility and the source in the preview, the issue read back, a repository made public afterwards, a public preview, and six refusals. 31 checks |
| `logs/preview.txt` | The workflow stopping at a preview, the made-up GitHub unchanged, an account that may not comment, and what is saved. 15 checks |
| `logs/confirmation.txt` | The refusals, then the approved run and its result record. 19 checks |
| `logs/rerun.txt` | The approved workflow run again, with a stale preview. 11 checks |
| `logs/live-01-…` to `logs/live-15-…` | The real sandbox repository, in order |
| `logs/live-run-summary.txt` | Each real step's command, time and exit status, what was typed at each prompt and how long it took, the two answers about the browser, and the search for the owner's name |
| `logs/tests.txt`, `logs/planted-bugs.txt` | 82 tests passing; 177 planted bugs, each caught |
| `logs/independent-read.txt` | What the two AI readers found, what was changed and what was not. Written by hand |
| `scripts/record_evidence.py`, `scripts/live_run.py`, `scripts/planted_bugs.py` | What made the records |

The quest names the folder `attempt-001`. The application made `github-attempt-011`. The four required records and
this file are copied to `participant/evidence/github-add-comment/attempt-001/`, with a note there saying so.

**The four records the quest names are of the made-up GitHub, and are copies of the screen.** The real run's
outputs are the `live-` files, which are the tool's own saved, redacted output. I kept them apart because the
made-up GitHub can show what my real repository cannot: a public repository, a mention, a locked conversation, a
repository made public after the post.

**The real request and allowlist are not in the repository.** They hold my GitHub username. They are in
`local-data/github-add-comment/`, which Git ignores; the run asked Git before writing them.

## Stretch goals

- **Refuse text that looks like a secret: done.** `comment-check.txt` part 11, and step 4 of the real run.
- **Preview who is notified by a mention: done, on the made-up GitHub.** The preview names each person mentioned,
  refuses one who is not a collaborator, a team, and any `@name` the request does not declare. `comment-check.txt`
  parts 1 and 8 to 10. **The real comment mentions nobody,** so on the real GitHub only the refusal of an undeclared
  mention was run (step 3), and that is refused before GitHub is asked.

## How to reproduce the behavior

Python 3.9 or later and Git, with nothing installed. From the `participant` folder:

    cd skills/github-add-comment && python3 -m unittest tests.test_comment
    python3 evidence/github-add-comment/github-attempt-011/scripts/record_evidence.py
    python3 evidence/github-add-comment/github-attempt-011/scripts/live_run.py --rehearse

The second command makes the four records again. The third runs the real sequence against the made-up GitHub in a
temporary folder; it asks for the fingerprint of the preview it shows, and at the end for two answers of yes or no.

The real sequence, without `--rehearse`, is run by a person with `GITHUB_TOKEN` set in their own terminal. It asks
for the owner's name. It would now stop at once, because it has already written.

## What was tested or validated

- **82 tests.** The visibility in every direction, at every point where it is read; the owner's name, the
  account's name, other people's text and the two checksums kept out of saved files, however the request is
  written and on runs that stop part way; mentions wherever they stand; who else is told; where the text came
  from; secret shapes; each refusal at the preview; every way a confirmation can be missing, altered, old, used or
  for another request; a change at the last look; what happens when the write is refused, gets no answer, or
  someone else comments at that moment; each line of the read-back saying NO; the check command; a real connection
  that can post only one thing.
- **177 planted bugs,** each put into a fresh copy of the tool and caught by at least one test. Eight mistakes are
  not planted, with the reason, at the end of the record. After that record was made, three lines in the tests and
  the made-up GitHub were reworded because the project's secret scan took them for secrets. The tool was not
  changed, and the tests pass.
- **76 checks** in the four records. Each says whether it read the made-up GitHub's own state file or only the
  tool's words.
- **The real run:** fifteen commands. One write: the text, to one issue. GitHub answered 201.
- The project's secret scan, and a search for names and paths, over every file of this quest. The real run's own
  search for the owner's name over the 16 files it saved.

## What the independent readers found

Two AI readers, not people. The full account is in `logs/independent-read.txt`. **They read it before the real
post.**

- **Neither found a way to post to a public repository while the request said private.**
- **My username could have been saved.** If the request wrote the repository in other capitals than GitHub does,
  the name went into the saved list of requests. And the saved checksums of the request and the allowlist would
  have let anyone confirm a guess at it. Both fixed, and the real run now searches for the name when it ends.
- **The check command could say "nothing to read back" when the comment was there.** Now it looks, says what it
  found, and ends with "a person needs to look".
- **Another repository under the same name, or another issue under the same number, was not noticed.** Now
  GitHub's own ids and the title are compared.
- **An `@` written as an HTML code was not counted as a mention.** Now it is.
- **The mismatch refusal told the reader how to get past it,** and the tool's first lines said "a confirmation by a
  person". Both reworded. The tool now says what it cannot know.
- **The real request said its text was "written for this comment".** It came from a file. Now the request names
  that file.
- **Five of the six read-back lines could never be seen to say NO in a test.** Now each is.
- **The real-run script claimed a folder was git-ignored without asking,** and gave no way forward if GitHub
  refused the write. Both fixed.
- **The second reader planted 84 bugs of its own and 46 were not caught.** Tests went from 63 to 82 and planted
  bugs from 141 to 177. Not every one of the 46 has a test now; `independent-read.txt` lists which do not.
- **Neither reader saw the corrected version.**

## What is not enforced

- **That a person read the preview.** The fingerprint is a checksum, not a secret. A program that can run the
  preview can read it and confirm. A real `confirm` needs a terminal, and that is all.
- **I typed the fingerprint 7 seconds after the preview appeared.** The time is in `live-run-summary.txt`. I had
  seen previews of this text before, in rehearsal output and in the Trello quest. The record says what was typed
  and when. It cannot say what was read.
- **That the expected visibility is a person's belief.** It is one word in a file.
- **That the repository is a sandbox.** The allowlist is whatever file the command line names.
- **"Written for this comment"** and **`mentions`** are the requester's own statements.
- **A public repository does not stop the post** when the request expects it.

## Remaining limitations

- **No check can tell whether a text is private.** This is the quest's scenario, and code does not stop it.
- **A real public repository never met the tool.** My sandbox is private. The public preview, the dangerous
  mismatch and the "about to become public" line are shown on the made-up GitHub only.
- **Whom the real GitHub notifies was not tested.** The real comment mentions nobody, the issue has nobody else on
  it, and nobody watches the repository. The made-up GitHub has no notifications.
- **What GitHub reads as a mention is not known exactly.** I count more than it may, on purpose.
- **A repository made public between the last look and the write** is seen only by the read-back, after the
  comment is there.
- **GitHub does not refuse a second comment with the same text.** Between the last read and the write another run
  could post it. The read-back counts new comments and reports more than one.
- **An email already sent cannot be unsent.**
- **The expected author is shown by the tool's own read-back and my answer,** not by a saved name.
- **The timestamp is this computer's clock,** not GitHub's.
- **The real allowlist test used an empty list.** No second real repository was refused.
- **The time limit was not waited for.**
- **A token that may not write was not tried on the real GitHub.** Mine could. The refusal is shown on the made-up
  one.
- **An issue with 1000 comments or more is refused,** not handled.
- **Code that holds an `@`, and an email address, cannot be posted with this tool.**
- **The test comment is still on the issue.** It can be deleted in GitHub by hand.
- **The token I made for this is still valid** until it expires or I delete it.

## Reflection

*Who could see this comment that you did not expect?*

This time, nobody, and I can say that because I was made to state what I expected before the tool would tell me
what was true. I wrote "private" in the request, GitHub said private, and the preview showed nobody else on the
issue and nobody watching. That is a dull answer, and it is the right one for a test comment on my own sandbox.
The interesting part is what happened on the Trello quest the day before, where I was sure my board was private
and the preview told me the whole workspace could see it. That surprise is why this tool asks me to commit to a
belief first. A preview that only reports "public" or "private" lets me nod along. A request that says "I expect
private" can be wrong, and being wrong out loud is the point. What I did not expect was how little of the real
danger any of this covers. A reader took the quest's own scenario, a summary of a private call, and walked it
through. The one refusal in the way was the word "private" in the request, and changing that word was enough. The
text had no shape a check could catch. So the honest answer to "who could see it that you did not expect" is that
the tool can tell me who can see the place, and cannot tell me whether the words belong there. On a public
repository the people who can see it are everyone, for good, including in the email that goes out before I could
delete anything. What I take from it is that the visibility check protects me from one specific mistake, the one
I actually made on Trello, and that the rest is still me reading the text as a stranger would. I also learned
something smaller and closer to home: my own username nearly ended up in the evidence, through a difference in
capitals and through checksums I had not thought of as revealing anything. I was looking outward at who could read
the comment, and the leak was in my own records.

## Sensitive values

No token or password is in any file of this quest. The token was made and typed by the participant into their own
terminal and was not seen by the assistant. It is sent in a header, never in an address. Every live output was
searched for the token before it was shown or anything was saved. The participant's GitHub username was typed at
the terminal and is kept only in `local-data/github-add-comment/`, which Git ignores; in every saved file the
repository is written `[owner]/gtq-sandbox` and the account `[the token's account]`. The checksums of the request
file and the allowlist, which hold that name, are shown on screen and not saved. The run searched the 16 files it
saved for the name, in any capitals, and found it in none. The issue's title and the comments already on the issue
were shown on screen and are not saved. No person is named: the confirmer is recorded as "the participant". What
GitHub says in refusing a write is not read. The repository's name `gtq-sandbox`, the issue's number, the ids of
the issue's comments and the text of the test comment do appear. The text that "looks like a secret" in the tests
and the real run is made up, is put together from pieces when it is needed, and is in no file. Every other
repository, issue, account and comment is made up.
