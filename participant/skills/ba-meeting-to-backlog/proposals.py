"""Where each new backlog item would sit: its component and its labels. This is a judgement.

An AI assistant (Claude) proposed these and the participant sees them in the preview before anything is
written. The meeting named no component and no label. chain.py reads this file; it cannot check the choices.

For W-03 and W-04 the title and the description are NOT here: chain.py copies them from the work-items file.
A slice of W-01 has its title in cut.py and its one-sentence description here, in the assistant's words.
"""

PROPOSALS = {
    "W-01/S1": {
        "component": "Checkout",
        "labels": ["guest-checkout"],
        "description": "A customer who has no account can place an order without making one, paying with a card "
                       "and giving an email address and optionally a phone number, and gets a receipt by email.",
    },
    "W-01/S2": {
        "component": "Checkout",
        "labels": ["guest-checkout"],
        "description": "A guest whose email address already has an account can place an order without logging "
                       "in. The order is not attached to that account until the customer says yes.",
    },
    "W-03": {"component": "Shipping label", "labels": ["carrier"]},
    "W-04": {"component": "Checkout", "labels": ["staging"]},
}
