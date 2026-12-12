# Story: guest checkout without an account

This is a short copy, made for the quality analysis in `analysis.md`. The full story is
`participant/context/stories/story-001.md`. **Everything here is made up**: the shop, the meeting the story came
from, and every value. No real system is described.

## The story

A customer who does not have an account can buy without making one.

## What the guest gives at the checkout

An email address (required), a phone number (optional), a name and a delivery address, and a card to pay with.

## Acceptance criteria

These are the 8 criteria of the full story that the meeting said. The full story has 13 more that its writer
assumed; they are left out here. The numbers are the full story's.

| # | Criterion |
|---|---|
| AC-01 | A guest who has filled in the checkout and presses "Place order" has an order placed. |
| AC-02 | The checkout did not require them to create an account. |
| AC-03 | With the email address left empty, the order is not placed. |
| AC-04 | With the phone number left empty, the order is placed. |
| AC-05 | With an email address that already has an account, the order is placed. |
| AC-06 | In that case the checkout did not require them to log in. |
| AC-07 | An order placed that way does not show under the existing account. |
| AC-08 | The receipt for the order is sent to the email address the guest gave. |

## Also decided in the meeting, and not part of this story

- The phone number goes on the shipping label only, for the carrier. It is not used for marketing.
- On the staging system, receipts go to a test address.
- After the order is placed, the guest is offered the chance to link it to an account with the same email
  address. The story's writer left this for a story of its own.

## Assumed here, and not said in the meeting

The analysis leans on these. Each is a guess of the full story's writer or of the analyst, and the owner may
say otherwise.

- The guest gives a name.
- The checkout is one page, called the Checkout page, with a "Place order" button.
- A placed order has an order reference, and the guest is shown it.
- There is a test card that can be used on the staging system.
- Payment is taken by one outside service, and email is sent by another.

## Not decided in the meeting

- What happens when a card is declined.
- What a guest sees once the order is placed.
- Nothing was said about speed, load, opening hours, who may see the data, or how long it is kept.
