# A made-up catalog of existing work, and three requests to test with

Written by an AI assistant (Claude) at the participant's direction. **Everything here is made up**: the events
company, its teams, its people, every identifier and every request. Nothing was read from a real system.

The first part is the catalog: thirteen items of existing work, in the form the approved search reads. The
second part, after the line `<!-- requests -->`, holds three requests that arrive later.

<!-- catalog -->

## WRK-201: Offline mode for the door check-in app

- Status: in progress
- Team: Door team
- Component: check-in
- Labels: mobile, reliability

Door staff lose signal in basement venues. The check-in app should keep scanning tickets with no connection and
send the scans when the connection returns, without marking anyone as arrived twice.

## WRK-202: Waitlist for sold-out events

- Status: open
- Team: Ticketing
- Component: ticketing
- Labels: sales

When an event sells out, visitors can join a waitlist. If a ticket is refunded, the first person on the waitlist
is offered it for 24 hours before it goes to the next.

## WRK-203: Reminder email two days before an event

- Status: done
- Team: Messaging
- Component: notifications
- Labels: email

Send every ticket holder a reminder two days before the event with the venue address, door time and a link to
their ticket. Organisers can switch it off for an event.

## WRK-204: Spreadsheet download for guest data

- Status: in progress
- Team: Organiser tools
- Component: registration
- Labels: reporting
- Source: organiser-forum-march#item-7

As an organiser, I want to download the guest data for one of my events as a spreadsheet, so that I can print
badges and give the venue final numbers.

Acceptance:
- one row for each guest, with name, email, ticket type and check-in time
- guests who cancelled are left out
- only the organiser of the event can download it
- the file opens in the usual spreadsheet programs

## WRK-205: Badge layout editor

- Status: open
- Team: Organiser tools
- Component: badges
- Labels: printing

Organisers want to choose what is printed on a badge: name, company, ticket type and a logo. A preview shows
one badge before the whole batch is printed.

## WRK-206: Seating chart for dinners

- Status: open
- Team: Organiser tools
- Component: seating
- Labels: planning

For seated dinners, organisers drag guests onto tables of a set size. The chart warns when a table is over
capacity and can be printed for the venue.

## WRK-207: Refund window setting

- Status: done
- Team: Ticketing
- Component: ticketing
- Labels: sales, policy

Each event has a refund window, set by the organiser, from no refunds to refunds until the day before. The
ticket page states it before payment.

## WRK-208: Delete guest data ninety days after an event

- Status: open
- Team: Privacy
- Component: registration
- Labels: privacy, retention

Guest data for an event must be deleted ninety days after it ends, unless the guest has an account. Organisers
are warned a week before, and the deletion is recorded.

## WRK-209: Add the speaker schedule to a calendar

- Status: in progress
- Team: Programme
- Component: programme
- Labels: calendar

Visitors can download the speaker schedule of an event as a calendar file, one entry for each talk with its room
and time, so that it shows in their own calendar.

## WRK-210: Capacity alert for venues

- Status: open
- Team: Door team
- Component: check-in
- Labels: safety

When the number of people checked in reaches ninety percent of the venue's capacity, the door lead gets an
alert, and a second one at the limit.

## WRK-211: Sponsor logos on the event page

- Status: done
- Team: Programme
- Component: event-page
- Labels: sponsors

Organisers upload sponsor logos in three tiers. The event page shows them in tier order, each linked to the
sponsor's own site.

## WRK-212: Dietary and access needs on the registration form

- Status: open
- Team: Organiser tools
- Component: registration
- Labels: forms, accessibility

The registration form can ask for dietary needs and access needs. Organisers see totals for the caterer and a
list of guests who asked for step-free access.

## WRK-213: Receipts with the buyer's company details

- Status: open
- Team: Ticketing
- Component: payments
- Labels: finance

Buyers can add a company name and tax number at checkout. The receipt shows them, and can be sent again from
the buyer's order page.

<!-- requests -->

# The three requests

Written after the catalog and the glossary. Each is one JSON object. The process reads the objects and nothing
else in this part: it is not told which request is which.

**REQ-1 is the mimic.** It duplicates `WRK-204`. It shares no title word with it, it is worded differently, it
comes from a different person on a different team, and it arrived as an email, where `WRK-204` is a story with
acceptance points.

```json
{"id": "REQ-1", "received_as": "email", "requester": "Imani Okafor", "team": "Partnerships",
 "title": "CSV export of attendee lists",
 "description": "Hi, for the autumn conference our hosts keep asking me for the attendee list and I have to copy it out by hand. Could we get an export button that gives a CSV for a single conference? One line per attendee: full name, mail address, which pass they bought and when they were scanned in at the door. Leave out anyone who cancelled. It should only work for the host who owns the conference, and it has to open in Excel. Mainly they need it for lanyards and to tell the hall how many are coming.",
 "component": "registration", "labels": ["reporting"]}
```

**REQ-2 is the near-miss.** It is about the same data in the same place, and it is the opposite job: putting
guests in, not getting them out. It is related to `WRK-204` and is different work.

```json
{"id": "REQ-2", "received_as": "ticket", "requester": "Tomas Lindqvist", "team": "Organiser tools",
 "title": "Bulk upload of attendees from Excel",
 "description": "As an organiser, I want to upload an Excel file of attendees to add them all to one of my events at once, so that I do not type in two hundred people by hand. One row for each attendee, with name, email and ticket type. Rows with a missing email are listed and skipped. Only the organiser of the event can upload.",
 "component": "registration", "labels": ["reporting"]}
```

**REQ-3 is genuinely new.** Nothing in the catalog is like it.

```json
{"id": "REQ-3", "received_as": "ticket", "requester": "Priya Raman", "team": "Organiser tools",
 "title": "Dark colour scheme for the organiser dashboard",
 "description": "Organisers working late at events ask for a dark colour scheme on the dashboard. It should follow the device setting by default, with a switch in the profile menu, and charts must stay readable in both schemes.",
 "component": "dashboard", "labels": ["design"]}
```
