# Made-up records from three systems

Written by an AI assistant (Claude) at the participant's direction. **Every record here is made up.** The systems'
names are used only as labels. No identifier, person, component or incident here exists in any real system, and
nothing here was read from one.

Thirteen made-up records from three systems: jira, trello and github. The report in `report.md` is made from this file.
The scoring rules were not adjusted on these records. They were tuned on `tuning-records.md`, and changed after each of
two independent readings (the first reader's own pairs are in `reader-records.md`). The count of answers on these
records was the same after each change: 3 likely, 1 worth a look, 52 rejected.
What the participant's assistant said each pair is, written before the tool was run on this file, is in `answers.json`.

Planted on purpose:

| What | Records |
|---|---|
| One piece of work in all three systems, under three different titles | `jira:PAY-311`, `github:issue-88`, `trello:card-51` |
| A near duplicate: the same complaint, with more work added to one of them | `jira:CAT-120`, `trello:card-63` |
| A look-alike: the same title, different substance, nothing else alike | `jira:OPS-77`, `github:issue-140` |
| A harder look-alike: the same title, component, reporter and week, different substance | `trello:card-70`, `github:issue-151` |
| Different work about one incident: a shared link, different substance | `github:issue-95` with `jira:PAY-311` and `trello:card-51` |
| The same work described in different words, with no link | `jira:CAT-131`, `trello:card-90` |
| A record like nothing else | `trello:card-80` |

## The records

### `jira:PAY-311`

```json
{
 "id": "jira:PAY-311",
 "system": "jira",
 "title": "Customers charged twice at checkout",
 "description": "When the payment page times out and the customer presses pay again, the card is charged twice. Seen on card orders after a gateway timeout. Each double charge needs a refund.",
 "component": "payments",
 "reporter": "user-07",
 "created": "2026-10-02",
 "links": [
  "incident:INC-2207"
 ]
}
```

### `github:issue-88`

```json
{
 "id": "github:issue-88",
 "system": "github",
 "title": "Retry after gateway timeout creates a second charge",
 "description": "The retry after a gateway timeout sends the payment again with no idempotency key, so the card is charged twice. Affects card orders when the payment page times out.",
 "component": "payments",
 "reporter": "user-12",
 "created": "2026-10-03",
 "links": [
  "incident:INC-2207"
 ]
}
```

### `trello:card-51`

```json
{
 "id": "trello:card-51",
 "system": "trello",
 "title": "Double billing complaints from support",
 "description": "Support has complaints from customers whose card was charged twice for one order after the payment page timed out. Each double charge needs a refund.",
 "component": "payments",
 "reporter": "user-07",
 "created": "2026-10-04",
 "links": [
  "incident:INC-2207"
 ]
}
```

### `github:issue-95`

```json
{
 "id": "github:issue-95",
 "system": "github",
 "title": "Add an alert for gateway timeouts",
 "description": "Page the person on call when the rate of gateway timeouts goes over two percent for five minutes. Add a panel to the operations board.",
 "component": "monitoring",
 "reporter": "user-12",
 "created": "2026-10-06",
 "links": [
  "incident:INC-2207"
 ]
}
```

### `jira:CAT-120`

```json
{
 "id": "jira:CAT-120",
 "system": "jira",
 "title": "Search results slow for long queries",
 "description": "Search takes over five seconds when the query has more than four words. The catalogue index is scanned in full for long queries.",
 "component": "search",
 "reporter": "user-03",
 "created": "2026-09-10",
 "links": []
}
```

### `trello:card-63`

```json
{
 "id": "trello:card-63",
 "system": "trello",
 "title": "Speed up catalogue search",
 "description": "Catalogue search is slow. Long queries of several words take more than five seconds. Look at the slow filter panel and the sort menu while there.",
 "component": "search",
 "reporter": "user-09",
 "created": "2026-09-15",
 "links": []
}
```

### `jira:OPS-77`

```json
{
 "id": "jira:OPS-77",
 "system": "jira",
 "title": "Login fails",
 "description": "Staff cannot log in to the admin console since the certificate on the single sign-on server expired. Renew the certificate.",
 "component": "admin-console",
 "reporter": "user-02",
 "created": "2026-08-01",
 "links": []
}
```

### `github:issue-140`

```json
{
 "id": "github:issue-140",
 "system": "github",
 "title": "Login fails",
 "description": "Shoppers on the mobile app get a wrong password message after typing a correct password when the keyboard autocorrects the email address field.",
 "component": "mobile-app",
 "reporter": "user-15",
 "created": "2026-10-28",
 "links": []
}
```

### `trello:card-70`

```json
{
 "id": "trello:card-70",
 "system": "trello",
 "title": "Export broken",
 "description": "The monthly sales export to a spreadsheet has the wrong currency symbol in the totals column.",
 "component": "reports",
 "reporter": "user-05",
 "created": "2026-11-02",
 "links": []
}
```

### `github:issue-151`

```json
{
 "id": "github:issue-151",
 "system": "github",
 "title": "Export broken",
 "description": "Exporting the customer list as a file stops at one thousand rows with no warning.",
 "component": "reports",
 "reporter": "user-05",
 "created": "2026-11-03",
 "links": []
}
```

### `jira:CAT-131`

```json
{
 "id": "jira:CAT-131",
 "system": "jira",
 "title": "Images missing on product pages",
 "description": "Product photos do not load for items added this week. The picture area stays blank.",
 "component": "catalogue",
 "reporter": "user-04",
 "created": "2026-11-10",
 "links": []
}
```

### `trello:card-90`

```json
{
 "id": "trello:card-90",
 "system": "trello",
 "title": "Broken thumbnails",
 "description": "New listings show an empty grey box where the thumbnail should be, since the storage bucket was moved.",
 "component": "storefront",
 "reporter": "user-11",
 "created": "2026-11-12",
 "links": []
}
```

### `trello:card-80`

```json
{
 "id": "trello:card-80",
 "system": "trello",
 "title": "Update holiday opening hours on the contact page",
 "description": "Change the opening hours shown on the contact page for the last two weeks of December.",
 "component": "website",
 "reporter": "user-09",
 "created": "2026-11-20",
 "links": []
}
```
