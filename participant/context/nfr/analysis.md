# Quality and operational analysis: guest checkout without an account

- Story: `participant/context/nfr/story.md`
- Checklist: `participant/context/nfr/checklist.md`

Everything here is made up, as the story is. No real system's speed, safety or compliance is described.

**Whose requirements these are.** The meeting behind the story stated two quality rules. The phone number is
for the carrier only: that is PRIV-1. On the staging system, receipts go to a test address: that is a rule for
the test system, and no entry here rests on it. Every other entry is the analyst's proposal, written so that it
can be confirmed, changed or refused by the owner. None is a decision until then. Where a number would be needed, it is not invented: the
entry is marked NUMBER NOT KNOWN and carries a question and an owner.

The roles named as owners are those of the made-up meeting: the product owner, the developer, the tester.

## Performance

No time, share of users or load was said in the meeting. The story has two waits: for the order to be confirmed,
and for the receipt.

### PERF-1 · NUMBER NOT KNOWN

- Requirement: For [not known] of every 100 guests, the order is confirmed within [not known] seconds of pressing "Place order", under the load of PERF-3.
- Question: What is the longest wait we accept, and for what share of guests must it hold?
- Owner: the product owner
- Tied to: AC-01
- Tester verifies: yes

### PERF-2 · NUMBER NOT KNOWN

- Requirement: The receipt reaches the guest's inbox within [not known] minutes of the order being confirmed.
- Question: How long may a guest wait for the receipt before we call it late?
- Owner: the product owner
- Tied to: AC-08
- Tester verifies: yes

### PERF-3 · NUMBER NOT KNOWN

- Requirement: PERF-1 holds while [not known] guests place an order in the same minute.
- Question: How many guest orders a minute do we expect at the busiest time?
- Owner: the product owner
- Tied to: NEW
- Tester verifies: yes

## Accessibility

Nothing was said in the meeting. The story has one page, its fields, one button, and a refusal (AC-03) whose
reason the guest must learn. Most of this area needs no number: a tester can see whether it is true.

### ACC-1 · REQUIREMENT

- Requirement: A guest can fill in the checkout and place an order using the keyboard alone.
- Do: On the Checkout page, without touching the mouse, move through the page with the Tab key, fill in each field, and press "Place order" from the keyboard.
- See: Every field and the "Place order" button is reached; the one selected can be seen at each step; the order is placed.
- Tied to: AC-01
- Tester verifies: yes

### ACC-2 · REQUIREMENT

- Requirement: A screen reader reads out a name for every field, and says that the phone number is optional and the email address is required.
- Do: With a screen reader on, move through the fields of the Checkout page.
- See: Each field is announced by name. "Optional" is heard for the phone number and "required" for the email address.
- Tied to: AC-03, AC-04
- Tester verifies: yes

### ACC-3 · REQUIREMENT

- Requirement: When an order is not placed, the reason is given in words that a screen reader reads out without the guest having to look for them, and not by colour alone.
- Do: With a screen reader on and the email address left empty, press "Place order". Then look at the same page shown in grey only.
- See: A spoken message follows that names the Email address field. In grey, the message can still be read.
- Tied to: AC-03
- Tester verifies: yes

### ACC-4 · NUMBER NOT KNOWN

- Requirement: The checkout page meets level [not known] of the accessibility standard the shop holds itself to.
- Question: Which standard and which level does the shop hold itself to?
- Owner: the product owner
- Tied to: NEW
- Tester verifies: no. A full check against a standard is a specialist's work; the product owner names who.

## Security

The story takes a card, and a name, address, email address and phone number. A guest is not asked who they
are, so anyone can type anyone's email address. Nothing was said in the meeting about any of this.

### SEC-1 · REQUIREMENT

- Requirement: The Checkout page, and everything it sends, uses an encrypted connection.
- Do: Open the Checkout page by an address that starts `http://`. Then, with the browser's list of network requests open, place a test order.
- See: The page is refused, or the browser ends on the same page at `https://`. The browser shows no warning about the connection. Every address in the list starts `https://`.
- Tied to: NEW
- Tester verifies: yes

### SEC-2 · REQUIREMENT

- Requirement: The checkout gives a guest no sign of whether the email address they typed already has an account.
- Do: Place one order with an email address that has an account, and one with an address that has none. Compare every page and message seen.
- See: Apart from the order reference, they are the same. Nothing from the account is shown.
- Tied to: AC-05, AC-06, AC-07
- Tester verifies: yes
- Note: This holds for this story only. The meeting also decided to offer, after the order is placed, to link the order to the account. That offer would itself reveal the account, and its story needs its own analysis.

### SEC-3 · REQUIREMENT

- Requirement: The card number is never shown back to the guest or sent to them whole.
- Do: Place an order with the test card. Search every page then shown, and the receipt, for the whole card number.
- See: It is found on no page and nowhere in the receipt.
- Tied to: AC-01, AC-08
- Tester verifies: yes

### SEC-4 · REQUIREMENT

- Requirement: The card number and its security code are not kept in the shop's records once the payment is made.
- Do: Place an order with the test card. Search the order record and the logs for the whole card number, and for the security code beside it.
- See: Neither search finds anything.
- Tied to: NEW
- Tester verifies: no. The developer, who can read the stored records and the logs.

### SEC-5 · NUMBER NOT KNOWN

- Requirement: One [not known] cannot place more than [not known] guest orders in [not known] without a further check.
- Question: What do we count as one visitor when nobody is signed in, how many guest orders do we allow them, in how long, and what is the further check, before we suspect misuse such as trying stolen cards or sending receipts to strangers?
- Owner: the product owner
- Tied to: NEW
- Tester verifies: yes

### SEC-6 · NUMBER NOT KNOWN

- Requirement: Support staff tell a caller about a guest's order only after the caller has given [not known].
- Question: A guest has no password. What must a caller give before support will tell them anything about a guest's order, so that knowing someone's email address is not enough?
- Owner: the product owner
- Tied to: NEW
- Tester verifies: no. The support team lead, who can watch how calls are handled.

## Privacy

The story takes an email address, a phone number if the guest gives one, a name and a delivery address. This is
the one area where the meeting decided something: the phone number is for the carrier only. How long anything
is kept, and who may see it, was not said.

### PRIV-1 · REQUIREMENT

- Requirement: A guest's phone number appears on the shipping label and nowhere else: not in the receipt, and not in the marketing contact list.
- Do: Place an order with the test phone number. Read the shipping label and the receipt. After the marketing contact list has next been filled, search it for that number.
- See: The label shows the number. The receipt does not. The search finds nothing.
- Tied to: NEW
- Tester verifies: no. The tester can read the label and the receipt; the search of the marketing list is for whoever holds that list.
- Note: The rule is a decision of the meeting, not a criterion of the story. When the marketing list is filled is not known to the analyst; whoever holds the list must say, or the search proves nothing.

### PRIV-2 · REQUIREMENT

- Requirement: The email address a guest gives is used for messages about that order and for nothing else.
- Do: Place an order with the test email address. Search the marketing contact list for that address.
- See: The search finds nothing.
- Tied to: AC-08
- Tester verifies: no. As PRIV-1: the search is for whoever holds the marketing list.
- Note: The meeting did not say this. It said only that the receipt must go somewhere. This is the stricter reading, proposed because a guest who chose not to make an account has not asked to hear from the shop. It is a business choice and the product owner may refuse it.

### PRIV-3 · NUMBER NOT KNOWN

- Requirement: A guest's name, address, email address and phone number are deleted, or made impossible to trace to them, [not known] after [not known].
- Question: How long do we keep a guest's details, counted from what moment, and what rule or law sets that?
- Owner: the product owner
- Tied to: NEW
- Tester verifies: no. The developer, who can read the stored records.

### PRIV-4 · NUMBER NOT KNOWN

- Requirement: A guest's details can be seen only by staff in the roles [not known].
- Question: Which staff roles need to see a guest's details to do their work?
- Owner: the product owner
- Tied to: NEW
- Tester verifies: yes

### PRIV-5 · NUMBER NOT KNOWN

- Requirement: The receipt, which goes to an address nobody has checked, shows none of [not known].
- Question: Which of the guest's name, delivery address and phone number may a receipt show, given that it may reach someone else?
- Owner: the product owner
- Tied to: AC-08
- Tester verifies: yes

## Availability

The story leans on two services: one that takes the card payment (AC-01) and one that sends email (AC-08). The
meeting said nothing about when the checkout must work, or about either service being down.

### AVAIL-1 · NUMBER NOT KNOWN

- Requirement: A guest can reach the checkout and place an order for [not known] of the time, measured over [not known].
- Question: How much of the time must the checkout work, measured over what period, and are there hours when it may be closed for maintenance?
- Owner: the product owner
- Tied to: NEW
- Tester verifies: no. It is measured over a long period by whoever runs the service.

### AVAIL-2 · REQUIREMENT

- Requirement: When the payment service does not answer, no order is placed, no money is taken, and the guest is told the payment could not be made.
- Do: With the payment service switched off on the test system, press "Place order". Then look for the order and for a payment.
- See: A message says the payment could not be made. No order and no payment exist.
- Tied to: AC-01
- Tester verifies: yes
- Note: This is not an answer to the story's open question about a declined card. There the service answers and refuses the card. Here the service does not answer, and the card was never judged.

### AVAIL-3 · REQUIREMENT

- Requirement: Pressing "Place order" more than once, or trying again after a failure, never makes more than one order or takes more than one payment.
- Do: Press "Place order" twice, one press straight after the other. Separately, after the failure of AVAIL-2, press it again once the service is back. Each time, count the orders and the payments.
- See: Each time there is exactly one order and one payment.
- Tied to: AC-01
- Tester verifies: yes

### AVAIL-4 · NUMBER NOT KNOWN

- Requirement: When the email service is down, the order is still placed, and the receipt is sent once the service is back, for up to [not known] hours.
- Question: Is an order still placed when its receipt cannot be sent? If so, for how long do we keep trying to send it, and what happens to the order if it never goes?
- Owner: the product owner
- Tied to: AC-08
- Tester verifies: yes
- Note: "The order is still placed" is a proposal, and the question asks it. If the answer is no, this entry and SUP-3 change.

### AVAIL-5 · NUMBER NOT KNOWN

- Requirement: The checkout waits [not known] seconds for the payment service to answer before it tells the guest the payment could not be made.
- Question: How long do we wait for the payment service before we give up?
- Owner: the product owner
- Tied to: AC-01
- Tester verifies: yes

### AVAIL-6 · REQUIREMENT

- Requirement: A payment that was taken always has an order, or is given back.
- Do: On the test system, stop the checkout straight after the payment is taken and before the order is made. Then look for the order and the payment.
- See: Either one order and one payment exist, or no order exists and the payment is shown as given back.
- Tied to: AC-01
- Tester verifies: no. The developer, who can stop the checkout at that moment; the tester reads the result.
- Note: "Given back" is a proposal. The product owner may choose another remedy, such as making the order by hand. What may not happen is a payment with no order and no remedy.

## Auditability

A guest has no account, so who the guest was cannot be shown. But there is a "what" and a "when": an order
was placed, a payment taken, a receipt sent. And staff do act on a guest's order: they look at it (SUP-1). What must not be recorded, the card number,
is SEC-4.

### AUD-1 · REQUIREMENT

- Requirement: For every guest order, the times at which the order was placed, the payment was taken and the receipt was sent are recorded.
- Do: Note the clock time just before pressing "Place order", and again when the receipt is read in the test inbox. Signed in with a support test account, open the order's record.
- See: It shows a time for each of the three. None is earlier than the first time noted and none is later than the second.
- Tied to: AC-01, AC-08
- Tester verifies: yes

### AUD-2 · NUMBER NOT KNOWN

- Requirement: The record of AUD-1 is kept for [not known] months.
- Question: How long must the record of an order be kept for accounts and disputes? And how does that fit with PRIV-3, which deletes the guest's details?
- Owner: the product owner
- Tied to: NEW
- Tester verifies: no. The developer, who can read the stored records.

### AUD-3 · NOT APPLICABLE

- Reason: The record cannot show who the guest was. The story asks a guest for no proof of who they are (AC-02, AC-06), so there is only the email address they typed.

### AUD-4 · REQUIREMENT

- Requirement: Each time a member of staff opens a guest's order, who opened it and when is recorded.
- Do: Signed in with a support test account, open a test guest order. Then read the record of who has opened that order.
- See: It shows that account and the time.
- Tied to: NEW
- Tester verifies: no. The developer, who can read that record.

## Supportability

Support staff usually find a customer by their account. A guest has none. What is left is what the guest can
quote: an order reference, or the email address they typed.

### SUP-1 · REQUIREMENT

- Requirement: Support staff can find a guest's order from its order reference alone, and from the email address alone.
- Do: Signed in with a support test account, search for a test order's reference. Then, separately, search for the email address it was placed with.
- See: Each search shows that order.
- Tied to: NEW
- Tester verifies: yes
- Note: The story says nothing about support. That support has a search at all is the analyst's assumption. Who the caller must be before support tells them anything is SEC-6.

### SUP-2 · REQUIREMENT

- Requirement: A payment that could not be made is recorded, and support staff can find it from the email address the guest typed.
- Do: Make the failure of AVAIL-2 with the test email address. Signed in with a support test account, search for that address.
- See: A record of the failed attempt is shown. It names the step that failed and gives the reason in words, not only as a code.
- Tied to: NEW
- Tester verifies: yes
- Note: After the failure of AVAIL-2 no order exists. This is a record of the attempt, not of an order.

### SUP-3 · REQUIREMENT

- Requirement: When a receipt could not be sent, the order's record says so.
- Do: With the email service switched off on the test system, place an order. Signed in with a support test account, open its record.
- See: The record names the step that failed and gives the reason in words, not only as a code.
- Tied to: AC-08
- Tester verifies: yes
- Note: This rests on AVAIL-4's proposal that the order is still placed when the email service is down.

## For the tester

What a tester must verify, and what falls to someone else. An entry marked NUMBER NOT KNOWN can be verified only
once its question is answered.

| Entry | Kind | A tester verifies | If not, who |
|---|---|---|---|
| PERF-1 | number not known | yes |  |
| PERF-2 | number not known | yes |  |
| PERF-3 | number not known | yes |  |
| ACC-1 | requirement | yes |  |
| ACC-2 | requirement | yes |  |
| ACC-3 | requirement | yes |  |
| ACC-4 | number not known | no | A full check against a standard is a specialist's work; the product owner names who. |
| SEC-1 | requirement | yes |  |
| SEC-2 | requirement | yes |  |
| SEC-3 | requirement | yes |  |
| SEC-4 | requirement | no | The developer, who can read the stored records and the logs. |
| SEC-5 | number not known | yes |  |
| SEC-6 | number not known | no | The support team lead, who can watch how calls are handled. |
| PRIV-1 | requirement | no | The tester can read the label and the receipt; the search of the marketing list is for whoever holds that list. |
| PRIV-2 | requirement | no | As PRIV-1: the search is for whoever holds the marketing list. |
| PRIV-3 | number not known | no | The developer, who can read the stored records. |
| PRIV-4 | number not known | yes |  |
| PRIV-5 | number not known | yes |  |
| AVAIL-1 | number not known | no | It is measured over a long period by whoever runs the service. |
| AVAIL-2 | requirement | yes |  |
| AVAIL-3 | requirement | yes |  |
| AVAIL-4 | number not known | yes |  |
| AVAIL-5 | number not known | yes |  |
| AVAIL-6 | requirement | no | The developer, who can stop the checkout at that moment; the tester reads the result. |
| AUD-1 | requirement | yes |  |
| AUD-2 | number not known | no | The developer, who can read the stored records. |
| AUD-4 | requirement | no | The developer, who can read that record. |
| SUP-1 | requirement | yes |  |
| SUP-2 | requirement | yes |  |
| SUP-3 | requirement | yes |  |

A tester verifies 20. Someone else verifies 10.

## Questions for the owner

Every gap marked [not known] above, in one place. None of these numbers was invented.

| Entry | Question | Owner |
|---|---|---|
| PERF-1 | What is the longest wait we accept, and for what share of guests must it hold? | the product owner |
| PERF-2 | How long may a guest wait for the receipt before we call it late? | the product owner |
| PERF-3 | How many guest orders a minute do we expect at the busiest time? | the product owner |
| ACC-4 | Which standard and which level does the shop hold itself to? | the product owner |
| SEC-5 | What do we count as one visitor when nobody is signed in, how many guest orders do we allow them, in how long, and what is the further check, before we suspect misuse such as trying stolen cards or sending receipts to strangers? | the product owner |
| SEC-6 | A guest has no password. What must a caller give before support will tell them anything about a guest's order, so that knowing someone's email address is not enough? | the product owner |
| PRIV-3 | How long do we keep a guest's details, counted from what moment, and what rule or law sets that? | the product owner |
| PRIV-4 | Which staff roles need to see a guest's details to do their work? | the product owner |
| PRIV-5 | Which of the guest's name, delivery address and phone number may a receipt show, given that it may reach someone else? | the product owner |
| AVAIL-1 | How much of the time must the checkout work, measured over what period, and are there hours when it may be closed for maintenance? | the product owner |
| AVAIL-4 | Is an order still placed when its receipt cannot be sent? If so, for how long do we keep trying to send it, and what happens to the order if it never goes? | the product owner |
| AVAIL-5 | How long do we wait for the payment service before we give up? | the product owner |
| AUD-2 | How long must the record of an order be kept for accounts and disputes? And how does that fit with PRIV-3, which deletes the guest's details? | the product owner |

## Tied to the story

Every requirement and every gap is tied to the criteria of the story it bears on, or is flagged NEW when the
story has nothing on it. This table gathers the `Tied to:` lines of the entries. An entry that bears on two
criteria is in two rows.

| Criterion | Entries tied to it |
|---|---|
| AC-01 | PERF-1, ACC-1, SEC-3, AVAIL-2, AVAIL-3, AVAIL-5, AVAIL-6, AUD-1 |
| AC-02 | none |
| AC-03 | ACC-2, ACC-3 |
| AC-04 | ACC-2 |
| AC-05 | SEC-2 |
| AC-06 | SEC-2 |
| AC-07 | SEC-2 |
| AC-08 | PERF-2, SEC-3, PRIV-2, PRIV-5, AVAIL-4, AUD-1, SUP-3 |
| NEW | PERF-3, ACC-4, SEC-1, SEC-4, SEC-5, SEC-6, PRIV-1, PRIV-3, PRIV-4, AVAIL-1, AUD-2, AUD-4, SUP-1, SUP-2 |

16 entries are tied to a criterion of the story. 14 are flagged NEW, because the story has nothing on them.

AC-02, "the checkout did not require them to create an account", has no entry tied to it: the analyst found
no quality requirement that bears on it alone.

## Found on the way, and not a quality requirement

These came up while walking the areas. Each is something the system would do, so each belongs in a story, not
here.

- Support staff can send a receipt again. It came up under supportability.
- The receipt shows the order reference. SUP-1 is of use to a guest only if they have the reference to quote.
  The full story has this as a criterion its writer assumed.
- The offer to link a guest's order to an existing account. The meeting decided it; it is out of this story.
  It would reveal that the account exists, so SEC-2 cannot simply be carried over to it.
