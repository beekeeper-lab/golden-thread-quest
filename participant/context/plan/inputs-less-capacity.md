# Inputs for the daily plan, with less capacity

Written by an AI assistant (Claude) at the participant's direction. **Everything here is made up**: the day, the
commitments, the work and its identifiers. Nothing here was read from a calendar or from any real system.

## The day

The same day and the same work as `inputs.md`, with one change: a customer call from 10:00 to 11:00 has landed in the
morning. That takes an hour of free time away.

Thursday 10 December 2026. A partial day: work stops at 15:00. Four commitments. From each gap of free time, 10% is
held back for interruptions. An item that can be split is never cut into a piece shorter than 25 minutes.

```json
{
 "kind": "day",
 "date": "2026-12-10",
 "start": "09:00",
 "end": "15:00",
 "buffer_percent": 10,
 "least_piece_minutes": 25,
 "commitments": [
  {
   "name": "Stand-up",
   "start": "09:30",
   "end": "10:00"
  },
  {
   "name": "Customer call",
   "start": "10:00",
   "end": "11:00"
  },
  {
   "name": "Planning meeting",
   "start": "11:30",
   "end": "12:30"
  },
  {
   "name": "Lunch",
   "start": "12:30",
   "end": "13:00"
  }
 ]
}
```

## The work, in rank order

The first item is the most important. One item (W-05) has no estimate. One (W-02) has a due date. One (W-04) says
it can be split.

```json
{
 "kind": "work",
 "items": [
  {
   "id": "W-01",
   "title": "Fix the checkout timeout",
   "estimate_minutes": 60
  },
  {
   "id": "W-02",
   "title": "Write the release notes",
   "estimate_minutes": 120,
   "due": "2026-12-11"
  },
  {
   "id": "W-03",
   "title": "Review the pricing change",
   "estimate_minutes": 30
  },
  {
   "id": "W-04",
   "title": "Clear the review queue",
   "estimate_minutes": 135,
   "can_split": true
  },
  {
   "id": "W-05",
   "title": "Update the supplier contract"
  },
  {
   "id": "W-06",
   "title": "Plan the January rota",
   "estimate_minutes": 25
  },
  {
   "id": "W-07",
   "title": "Reply to the supplier",
   "estimate_minutes": 20
  },
  {
   "id": "W-08",
   "title": "Tidy the shared drive",
   "estimate_minutes": 15
  }
 ]
}
```
