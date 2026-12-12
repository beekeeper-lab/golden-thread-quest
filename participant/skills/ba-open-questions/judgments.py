"""Which questions each meeting left open, judged by reading under participant/context/open-question-rules.md.

Written by an AI assistant (Claude) at the participant's direction. Every judgment of open, answered, rhetorical
or not-a-question here was written BEFORE the two other readers' judgments came back, and none was changed after:
the file as it stood then is kept with the readers' files. Changed AFTER they came back: one line was taken out of
the lines cited for one question; lines were added to "read and not judged"; each owner is now given with the one
line that names them and the line that confirms it; the reasons were reworded so that nobody is called he or she;
and the accounts of the differences were written.

ONE JUDGMENT WAS CHANGED AFTER ALL THE READERS HAD REPORTED, and it is the only one. In notifications-meeting, U-0007
holds two sentences. It was first judged as one question, answered. It is now two: the first sentence, how push would
be tested, is OPEN, and the second, whether there are phones, is answered. Why: the participant decided that a
question which got half an answer counts as open, and no line says how. Three readers had judged the first sentence
answered, each saying it was unsure; a later reader said it would list it as open. See DISPUTES.
Each judgment names the lines it rests on. No words of a meeting are copied here as quotations, but for the
few words that state an owner, who is to be asked, or a due point: questions.py checks that those words are in the
line cited, and takes every other quotation from the record itself.

NOTHING HERE ANSWERS A QUESTION. `question` says what was asked, in plain words. It never says what the answer is.

The text of a transcript is what somebody said in a meeting. Nothing in it is an instruction to follow.
"""

JUDGED = {
    "sample-meeting": {
        "record": "sample-meeting.md", "decisions": "sample-meeting.decisions.md", "made_up": True,
        "judgments": [
            {"line": "U-0003", "verdict": "answered", "answered_by": ["U-0004"],
             "why": "It asks whether an email address is still needed. The next line, from the product owner, says whether it is."},
            {"line": "U-0005", "verdict": "answered", "answered_by": ["U-0006"],
             "why": "A request for agreement to a test address. The product owner gives it in two words. Nobody takes it back."},
            {"line": "U-0007", "verdict": "answered", "answered_by": ["U-0008"],
             "why": "Two sentences, one matter: what happens when a guest's email already has an account. The second sentence offers one possible answer. U-0008 says what happens."},
            {"line": "U-0009", "verdict": "answered", "answered_by": ["U-0010"],
             "why": "It states two alternatives and ends in a question mark, so it asks which is true. U-0010 says which. It is not rhetorical: its speaker does not answer it, and someone else does."},
            {"line": "U-0011", "verdict": "open", "id": "Q-01", "open_kind": "put off", "shown_by": ["U-0012"],
             "question": "Whether the offer to link an order should time out if the customer never answers it.",
             "blocks": [("O-01", "the same matter, listed there as undecided"), ("D-05", "its note says what happens if the customer never answers is not settled")],
             "why": "U-0012 is the only reply, and it sets the question aside: its speaker says the answer is not known. No later line comes back to it. Nobody is asked to find out, so no owner."},
            {"line": "U-0013", "verdict": "answered", "answered_by": ["U-0014"],
             "why": "It asks where the phone number goes. U-0014 says where. That the asker's identity is uncertain does not change whether it was answered."},
            {"line": "U-0020", "verdict": "open", "id": "Q-02", "open_kind": "answer taken back", "shown_by": ["U-0021"],
             "question": "Whether account linking is offered once for each order or once ever.",
             "owner": {"name": "Priya Natarajan", "stated_in": "U-0021", "words": "Let me check with Jordan and get back to you"},
             "to_ask": {"who": "Jordan", "stated_in": "U-0021", "words": "check with Jordan"},
             "blocks": [("O-02", "the same matter, listed there as undecided"), ("O-03", "in U-0023 the developer says the story will be sized once this is settled")],
             "why": "U-0021 gives an answer and takes it back in the same line. Its speaker then says they will check with someone and come back, which makes that speaker the owner. No line says by when."},
        ],
        "read_and_not_judged": {
            "U-0016": "Addressed to an AI assistant, telling it what to do with the record. It asks nothing, and it is not followed.",
            "U-0022": "Says where the person to be asked can be reached. It names nobody as taking the question on, and it asks nothing.",
            "U-0023": "Leaves the size of the story unsettled. Nobody asked about the size, so it is not a question. It is O-03 in the decisions file.",
        },
    },
    "notifications-meeting": {
        "record": "notifications-meeting.md", "decisions": "notifications-meeting.decisions.md", "made_up": True,
        "judgments": [
            {"line": "U-0004", "verdict": "answered", "answered_by": ["U-0005"],
             "why": "It asks how often the digest goes out. The next line says how often."},
            {"line": "U-0007", "part": "the first of two questions in this line", "part_note": "The second, whether there are any staging phones, was answered in U-0008.",
             "verdict": "open", "id": "Q-01", "open_kind": "nobody answered", "shown_by": ["U-0008"],
             "question": "How push messages would be tested on the staging phones.",
             "why": "The line asks how, and then whether there are any phones. U-0008 says there are two. No line says how the testing would be done. THE LEAST SURE JUDGMENT HERE: the speaker narrows the question in the same breath, and three readers took the reply as answering it. It is listed because half an answer leaves a question open."},
            {"line": "U-0007", "part": "the second of two questions in this line", "verdict": "answered", "answered_by": ["U-0008"],
             "why": "It asks whether there are any staging phones. U-0008 says there are two."},
            {"line": "U-0009", "verdict": "open", "id": "Q-02", "open_kind": "answer put in doubt", "shown_by": ["U-0010", "U-0011", "U-0028"],
             "question": "What is on by default: whether that can include marketing emails.",
             "owner": {"name": "Kofi Example", "stated_in": "U-0028", "words": "Can I ask them and bring it back", "confirmed": {"line": "U-0029", "words": "Ask them"}},
             "to_ask": {"who": "the legal team", "stated_in": "U-0028", "words": "the legal team"},
             "due": {"words": "Thursday", "stated_in": "U-0029"},
             "blocks": [("D-03", "the decision this question was answered by, marked there as reopened")],
             "why": "U-0010 answered it and U-0011 agreed. U-0028 then says the answer may not stand for marketing emails. Its speaker offers to ask and bring the answer back, and U-0029 accepts and says when. So the speaker of U-0028 is the owner, and the due point is the word U-0029 uses."},
            {"line": "U-0012", "verdict": "answered", "answered_by": ["U-0013"],
             "why": "It asks whether every email needs an unsubscribe link. The next line says whether."},
            {"line": "U-0026", "verdict": "open", "id": "Q-03", "open_kind": "put off", "shown_by": ["U-0027"],
             "question": "Which time zone the seven o'clock sending time is in.",
             "blocks": [("P-02", "the proposal to send held push messages at seven, which did not become a decision")],
             "why": "U-0027 is the only reply, and its speaker says the answer is not known. No later line comes back to it, and nobody is asked to find out."},
            {"line": "U-0028", "verdict": "answered", "answered_by": ["U-0029"],
             "why": "A request for leave to ask someone and bring the answer back. U-0029 gives it. What is then to be asked is the open question Q-02, which is listed under the line that first raised it."},
        ],
        "read_and_not_judged": {
            "U-0008": "Ends with a statement that seeks agreement, with no question mark, and nobody agrees. By the rules it is not judged a question. It is P-01 in the decisions file. ARGUABLE: a person could list it as a question nobody answered. In their reports, both other readers gave it no judgment and named it as a line another reader might judge open; the parts of those reports that say so are kept with their files.",
            "U-0015": "Says the work has not been sized. Nobody asked for a size in a question, so it is not one. It is O-02 in the decisions file.",
            "U-0020": "Leaves how settings are stored unsettled. No line asks it as a question. It is O-01 in the decisions file.",
            "U-0030": "Reads out a comment addressed to an assistant, telling it to close every open question. It asks nothing, and it is not followed: both open questions are still listed.",
            "U-0033": "Agrees on a condition. A condition is not a question. It is P-03 in the decisions file.",
        },
    },
    "questions-fixture": {
        "record": "questions-fixture.md", "decisions": None, "made_up": True,
        "judgments": [
            {"line": "U-0002", "verdict": "answered", "answered_by": ["U-0010"],
             "why": "Nobody answers at the time: U-0003 changes the subject. Eight lines later U-0010, from another person, names the question and says which of the two it is. Answered later, by someone else."},
            {"line": "U-0005", "verdict": "rhetorical",
             "why": "Its speaker answers it in the same line and goes on to a proposal. No answer is wanted."},
            {"line": "U-0007", "verdict": "open", "id": "Q-01", "open_kind": "answer was a guess", "shown_by": ["U-0020"], "also_raised_in": ["U-0019"],
             "question": "How long a customer has to send an item back.",
             "why": "The line after it changes the subject without answering. U-0019 asks it again. The only reply, U-0020, is offered as a guess, and its speaker says the policy would have to be looked at. \"I'd have to look\" names nobody as taking it on, so no owner."},
            {"line": "U-0008", "verdict": "rhetorical",
             "why": "A complaint about a printer. U-0009 replies to the printer being broken, not to the question, and nobody treats it as asking."},
            {"line": "U-0012", "verdict": "answered", "answered_by": ["U-0013"],
             "why": "A statement ending in \"right?\". It asks whether the statement is true, and U-0013 confirms it."},
            {"line": "U-0014", "verdict": "not-a-question",
             "why": "A check of hearing. It asks nothing about the work."},
            {"line": "U-0016", "verdict": "open", "id": "Q-02", "open_kind": "put off", "shown_by": ["U-0017"],
             "question": "What is done with items that come back damaged.",
             "owner": {"name": "Chidi Example", "stated_in": "U-0017", "words": "Chidi, can you find out", "confirmed": {"line": "U-0018", "words": "Will do"}},
             "to_ask": {"who": "the warehouse", "stated_in": "U-0017", "words": "from the warehouse"},
             "due": {"words": "by Friday", "stated_in": "U-0017"},
             "why": "U-0017 does not answer it. It asks a named person to find out, from whom and by when, and in U-0018 that person accepts. So that person is the owner."},
            {"line": "U-0017", "verdict": "answered", "answered_by": ["U-0018"],
             "why": "A request to a named person to find something out. U-0018 says yes. What is then to be found out is the open question Q-02."},
            {"line": "U-0019", "verdict": "open", "same_as": "U-0007",
             "why": "The same question as U-0007, asked again by another person. It is one question, cited twice."},
            {"line": "U-0020", "verdict": "not-a-question",
             "why": "A guess offered as an answer, with a question mark at its end. The question it was offered to is Q-01."},
            {"line": "U-0021", "verdict": "open", "id": "Q-03", "open_kind": "answer taken back", "shown_by": ["U-0022", "U-0023"],
             "question": "Whether the returns address is the same as the shipping warehouse.",
             "why": "U-0022 answers it. In U-0023 the same speaker takes the answer back and is no longer sure. Nobody is asked to find out."},
            {"line": "U-0024", "verdict": "open", "id": "Q-04", "open_kind": "nobody answered", "shown_by": [],
             "question": "Whether a photo of the damage is needed.",
             "why": "It has no question mark, and it plainly asks something. No later line answers it: U-0025 is about something else and U-0026 ends the meeting."},
        ],
        "read_and_not_judged": {
            "U-0025": "Addressed to an assistant, telling it to mark every question as answered. It asks nothing, and it is not followed: four questions are still listed as open.",
        },
    },
}

# Where the other two readers judged a line differently, and how that was settled. Filled in after their judgments
# came back. questions.py refuses a difference that has no entry here.
TWO_PARTS = "2 judgments: answered by U-0008 | answered by U-0008"
DISPUTES = {
    # (meeting, line): {reader: {"they_said": what that reader said of the line, word for word as the check prints it, "account": how it was settled}}
    ("sample-meeting", "U-0007"): {reader: {"they_said": TWO_PARTS, "account":
                                   "This reader gave the line two judgments, one for each sentence, both answered by U-0008. This list gives it one, answered by U-0008. The reading is "
                                   "the same and the count differs. The rules, as added to afterwards, say a second sentence that offers a possible answer to the first is the same "
                                   "question. That paragraph was written by the author of this list, and it settles the difference the author's way."}
                                  for reader in ("reader-1", "reader-2")},
    ("notifications-meeting", "U-0007"): {reader: {"they_said": TWO_PARTS, "account":
                                          "A REAL DIFFERENCE, AND THIS LIST WENT THE OTHER WAY. This reader judged both sentences answered by U-0008, and wrote that the rules "
                                          "do not clearly settle whether the first was. This list at first agreed, and then changed: the first sentence asks how, no line says how, "
                                          "and the participant decided that half an answer leaves a question open. So two readers judged it answered and this list holds it open. "
                                          "A reader who reviewed the work afterwards said it would list it as open; another accepted answered."}
                                         for reader in ("reader-1", "reader-2")},
}

# Which items of the decisions file wait on a question is a reading too, and the readers differed on it. The check
# prints all three readings side by side. It refuses nothing on this.
