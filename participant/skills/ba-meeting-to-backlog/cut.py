"""The cut of story-001 (work item W-01) into slices. This is a judgement, not something a program worked out.

An AI assistant (Claude) proposed the cut and the participant agreed it. chain.py reads it and checks its form:
every criterion of the story in exactly one slice, and nothing named that the story does not hold. chain.py
cannot check that the cut is a good one.

What is NOT written here, because chain.py reads it from the story each time: the words of each criterion,
whether it is SAID or ASSUMED, the lines of the meeting it quotes, and the open question it answers.

needs  the slices that must be built before this one. Slice 1 needs none.
note   a sentence the backlog item carries, or None.
"""

CUT = {
    "story": "story-001",
    "work_item": "W-01",
    "slices": [
        {
            "id": "S1",
            "title": "Guest checkout: place an order without an account and get a receipt by email",
            "criteria": ["AC-01", "AC-02", "AC-03", "AC-04", "AC-08"],
            "needs": [],
            "note": "Before release: what happens when a card is declined is not decided (the story's Q-03).",
        },
        {
            "id": "S2",
            "title": "Guest checkout with an email address that already has an account",
            "criteria": ["AC-05", "AC-06", "AC-07"],
            "needs": ["S1"],
            "note": "Not decided: what happens if the customer never answers the offer to link (the meeting's Q-01).",
        },
        {
            "id": "S3",
            "title": "Guest checkout: what a guest sees for a wrong email address or a declined card",
            "criteria": ["AC-10", "AC-11", "AC-12", "AC-13", "AC-14", "AC-15", "AC-16"],
            "needs": ["S1"],
            "note": None,
        },
        {
            "id": "S4",
            "title": "Guest checkout: what the Order confirmed page and the receipt show",
            "criteria": ["AC-09", "AC-17", "AC-18", "AC-19", "AC-20", "AC-21"],
            "needs": ["S1"],
            "note": None,
        },
    ],
}
