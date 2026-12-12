# Records the thresholds were tuned on

Written by an AI assistant (Claude) at the participant's direction. **Every record here is made up.** The systems'
names are used only as labels. No identifier, person, component or incident here exists in any real system, and
nothing here was read from one.

Twelve made-up records from three systems. The scoring rules were adjusted while looking at these, and only these.
The answers written by hand are in `tuning-answers.json`. This set is NOT the one the report is made from.

## The records

### `jira:WEB-201`

```json
{
 "id": "jira:WEB-201",
 "system": "jira",
 "title": "Password reset email never arrives",
 "description": "Customers who ask for a password reset do not get the email. The mail queue shows the reset messages stuck since the template change on Monday.",
 "component": "accounts",
 "reporter": "user-21",
 "created": "2026-07-06",
 "links": [
  "incident:INC-1904"
 ]
}
```

### `github:issue-31`

```json
{
 "id": "github:issue-31",
 "system": "github",
 "title": "Reset mails stuck in queue after template change",
 "description": "Reset messages are stuck in the mail queue since the template change. The new template has a field the sender rejects, so the password reset email is never sent.",
 "component": "accounts",
 "reporter": "user-24",
 "created": "2026-07-07",
 "links": [
  "incident:INC-1904"
 ]
}
```

### `trello:card-12`

```json
{
 "id": "trello:card-12",
 "system": "trello",
 "title": "Invoice PDF shows wrong tax rate",
 "description": "The invoice PDF for orders shipped abroad shows the home tax rate instead of the rate of the destination country.",
 "component": "billing",
 "reporter": "user-22",
 "created": "2026-07-15",
 "links": []
}
```

### `github:issue-40`

```json
{
 "id": "github:issue-40",
 "system": "github",
 "title": "Tax on invoices for foreign orders",
 "description": "Invoice for orders shipped abroad shows the home tax rate, not the rate of the destination country. Seen on the PDF.",
 "component": "billing",
 "reporter": "user-26",
 "created": "2026-07-17",
 "links": []
}
```

### `jira:WEB-230`

```json
{
 "id": "jira:WEB-230",
 "system": "jira",
 "title": "Dashboard charts load slowly",
 "description": "The dashboard charts take ten seconds to load for accounts with more than two years of order history.",
 "component": "dashboard",
 "reporter": "user-23",
 "created": "2026-08-03",
 "links": []
}
```

### `trello:card-19`

```json
{
 "id": "trello:card-19",
 "system": "trello",
 "title": "Make the dashboard faster",
 "description": "The whole dashboard feels slow. Charts take ten seconds for accounts with long order history. The menu and the notification badge are slow too.",
 "component": "dashboard",
 "reporter": "user-25",
 "created": "2026-08-06",
 "links": []
}
```

### `jira:WEB-244`

```json
{
 "id": "jira:WEB-244",
 "system": "jira",
 "title": "Page not found",
 "description": "The help link in the footer of the checkout page leads to a page not found error since the help centre moved.",
 "component": "checkout",
 "reporter": "user-21",
 "created": "2026-08-10",
 "links": []
}
```

### `github:issue-52`

```json
{
 "id": "github:issue-52",
 "system": "github",
 "title": "Page not found",
 "description": "Opening a product that was deleted from the catalogue gives a blank screen where a page not found message should be shown.",
 "component": "catalogue",
 "reporter": "user-27",
 "created": "2026-05-02",
 "links": []
}
```

### `trello:card-25`

```json
{
 "id": "trello:card-25",
 "system": "trello",
 "title": "Write the review of the mail incident",
 "description": "Write up what went wrong with the mail queue, who was told and when, and book the review meeting.",
 "component": "operations",
 "reporter": "user-22",
 "created": "2026-07-09",
 "links": [
  "incident:INC-1904"
 ]
}
```

### `github:issue-58`

```json
{
 "id": "github:issue-58",
 "system": "github",
 "title": "Upgrade the date library",
 "description": "Move to the next major version of the date library before support for the old one ends in spring.",
 "component": "platform",
 "reporter": "user-24",
 "created": "2026-08-20",
 "links": []
}
```

### `trello:card-28`

```json
{
 "id": "trello:card-28",
 "system": "trello",
 "title": "Notifications arrive twice",
 "description": "Order notifications are sent twice when an order is edited within a minute of being placed.",
 "component": "notifications",
 "reporter": "user-25",
 "created": "2026-08-11",
 "links": []
}
```

### `jira:WEB-251`

```json
{
 "id": "jira:WEB-251",
 "system": "jira",
 "title": "Notifications arrive twice",
 "description": "Staff get the low stock notification twice each morning since the scheduler was moved to the new server.",
 "component": "notifications",
 "reporter": "user-25",
 "created": "2026-08-12",
 "links": []
}
```
