# Release data: the shop, release 2026.12

**Everything here is made up**: the shop, the release, the work items, the builds and the test results. No real
product or tracker is described, and nothing here is posted or published anywhere.

- Product: the shop
- Release: 2026.12
- Build: build-412
- Release record: evidence/release-record.md

The release record says what was in the build that customers received. A test result says which build the test
ran on and how it ended. Both are files in the `evidence` folder beside this file.

## Work items

Each item has the title the team used, the state the tracker shows, and two short facts for a reader: the
`Subject` and the `Change`. The release notes are built from those two, never from the title.

### WRK-310 · Guest checkout: skip account creation step (FE)

- State: done
- Subject: you
- Change: can now check out without creating an account
- Test result: evidence/test-WRK-310.md

### WRK-311 · Send receipt to guest email from order record

- State: done
- Subject: your receipt
- Change: is now sent to the email address you gave at checkout, with no account needed
- Test result: evidence/test-WRK-311.md

### WRK-312 · Make phone field optional in checkout form validation

- State: done
- Subject: a phone number
- Change: is no longer required to place an order
- Test result: evidence/test-WRK-312.md

### WRK-314 · Fix null phone crash in ReceiptMailer

- State: done
- Subject: your receipt
- Change: now arrives even if you gave no phone number
- Test result: evidence/test-WRK-314.md

### WRK-315 · Print phone on shipping label only (label template v2)

- State: done
- Subject: your phone number
- Change: is now shown to the carrier on the shipping label and nowhere else

### WRK-316 · Address lookup: cache postcode responses

- State: done
- Subject: the address lookup at checkout
- Change: now fills in your address with less waiting
- Test result: evidence/test-WRK-316.md

### WRK-317 · Map card decline codes to user-facing messages

- State: done
- Subject: the message shown when a card is declined
- Change: now says what you can do next
- Test result: evidence/test-WRK-317.md

### WRK-318 · Offer to link guest order to existing account

- State: merged, not released
- Subject: you
- Change: can now link an order placed as a guest to your account
- Test result: evidence/test-WRK-318.md

### WRK-319 · Gift wrapping option (spike + UI)

- State: in progress
- Subject: you
- Change: can now add gift wrapping to an order

### WRK-320 · Show order reference in receipt header

- State: done
- Test result: evidence/test-WRK-320.md

## Known issues

### KI-01

- Issue: If your card is declined, the message may not yet say why.
- Relates to: WRK-317

### KI-02

- Issue: On some phones the address lookup can be slow to answer.
- Relates to: WRK-316
