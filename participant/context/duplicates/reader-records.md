# Records written by an independent reader

**Every record here is made up.** These 30 records were written by a second AI session (not a person), which was
asked to attack the tool with pairs its author had not seen. They are kept here as that reader wrote them. The rules
were changed after the reader's findings, so these records have since been used for tuning: `reader-report.md` is
what the tool says of them now, and the proof says what it said of them before.

## The records

### `jira:APP-1`

```json
{
 "id": "jira:APP-1",
 "system": "jira",
 "title": "App crashes when uploading a photo",
 "description": "The mobile application closes unexpectedly whenever someone attaches a picture larger than ten megabytes to a message.",
 "component": "mobile",
 "reporter": "user-21",
 "created": "2026-05-01"
}
```

### `github:issue-501`

```json
{
 "id": "github:issue-501",
 "system": "github",
 "title": "Crash on large image attachment",
 "description": "Sending an image bigger than 10 MB in chat terminates the iOS client immediately; memory spikes during resize.",
 "component": "ios-client",
 "reporter": "user-22",
 "created": "2026-05-02"
}
```

### `jira:OPS-900`

```json
{
 "id": "jira:OPS-900",
 "system": "jira",
 "title": "Follow-up from incident INC-3001",
 "description": "Rotate the database credentials that were exposed in the deploy log and store new ones in the vault.",
 "component": "platform",
 "reporter": "user-30",
 "created": "2026-06-01",
 "links": [
  "incident:INC-3001"
 ]
}
```

### `trello:card-900`

```json
{
 "id": "trello:card-900",
 "system": "trello",
 "title": "Follow-up from incident INC-3001",
 "description": "Write the customer notice about Tuesday's outage, get legal approval, publish on the status site.",
 "component": "platform",
 "reporter": "user-30",
 "created": "2026-06-02",
 "links": [
  "incident:INC-3001"
 ]
}
```

### `github:issue-610`

```json
{
 "id": "github:issue-610",
 "system": "github",
 "title": "Page not loading",
 "description": "Environment: production. Browser: Chrome. Steps to reproduce: open the pricing page. Expected result: page loads. Actual result: blank screen, console shows script blocked.",
 "component": "web",
 "reporter": "user-40",
 "created": "2026-07-01"
}
```

### `trello:card-610`

```json
{
 "id": "trello:card-610",
 "system": "trello",
 "title": "Page not loading",
 "description": "Environment: production. Browser: Chrome. Steps to reproduce: open the careers page. Expected result: page loads. Actual result: spinner forever, server returns gateway timeout.",
 "component": "web",
 "reporter": "user-41",
 "created": "2026-07-03"
}
```

### `jira:DOC-7`

```json
{
 "id": "jira:DOC-7",
 "system": "jira",
 "title": "Fix typo",
 "description": "Fix typo on pricing page footer",
 "component": "website",
 "created": "2026-08-01"
}
```

### `github:issue-707`

```json
{
 "id": "github:issue-707",
 "system": "github",
 "title": "Rebuild pricing page",
 "description": "Rebuild the whole pricing page: new plans table, footer links, fix typo in the enterprise tier, add currency switcher and annual toggle.",
 "component": "website",
 "created": "2026-08-03"
}
```

### `jira:NM-1`

```json
{
 "id": "jira:NM-1",
 "system": "jira",
 "title": "Near miss one",
 "description": "zq00x zq01x zq02x zq03x zq04x zq05x zq06x zq07x zq08x zq09x zq10x zq11x zq12x zq13x zq14x zq15x zq16x zq17x zq18x zq19x zq20x zq21x zq22x zq23x zq24x zq25x zq26x zq27x zq28x zq29x zq30x zq31x zq32x zq33x zq34x zq35x zq36x zq37x zq38x zq39x zq40x zq41x",
 "component": "nmcomp"
}
```

### `github:nm-1`

```json
{
 "id": "github:nm-1",
 "system": "github",
 "title": "Near miss two",
 "description": "zq00x zq01x zq02x zq03x zq04x zq05x zq06x zq07x zq08x zq09x zq10x zq11x zq12x zq13x zq14x zq15x zq16x zq17x zq18x zq19x zq20x zq21x zq22x zq23x zq24x yk00x yk01x yk02x yk03x yk04x yk05x yk06x yk07x yk08x yk09x yk10x yk11x yk12x yk13x yk14x yk15x yk16x yk17x yk18x yk19x yk20x yk21x yk22x yk23x yk24x yk25x yk26x yk27x yk28x yk29x",
 "component": "nmcomp"
}
```

### `jira:GRP-1`

```json
{
 "id": "jira:GRP-1",
 "system": "jira",
 "title": "Refund mail doubled",
 "description": "Customers receive the refund confirmation email twice when a partial refund is issued from the admin panel.",
 "component": "refunds",
 "reporter": "user-60",
 "created": "2026-03-01",
 "links": [
  "incident:INC-4000"
 ]
}
```

### `jira:GRP-2`

```json
{
 "id": "jira:GRP-2",
 "system": "jira",
 "title": "Two refund emails",
 "description": "Customers receive the refund confirmation email twice when a partial refund is issued from the admin panel.",
 "component": "refunds",
 "reporter": "user-61",
 "created": "2026-03-02",
 "links": [
  "incident:INC-4000"
 ]
}
```

### `github:grp-3`

```json
{
 "id": "github:grp-3",
 "system": "github",
 "title": "Refund confirmation sent twice",
 "description": "Customers receive the refund confirmation email twice when a partial refund is issued from the admin panel.",
 "component": "refunds",
 "reporter": "user-62",
 "created": "2026-03-02",
 "links": [
  "incident:INC-4000"
 ]
}
```

### `trello:grp-4`

```json
{
 "id": "trello:grp-4",
 "system": "trello",
 "title": "Double refund notice",
 "description": "Customers receive the refund confirmation email twice when a partial refund is issued from the admin panel.",
 "component": "refunds",
 "reporter": "user-63",
 "created": "2026-03-03",
 "links": [
  "incident:INC-4000"
 ]
}
```

### `jira:CH-1`

```json
{
 "id": "jira:CH-1",
 "system": "jira",
 "title": "Backup halts",
 "description": "The nightly backup job stops halfway when the archive disk is nearly full and leaves a partial file behind.",
 "component": "chain"
}
```

### `trello:ch-2`

```json
{
 "id": "trello:ch-2",
 "system": "trello",
 "title": "Sprint leftovers",
 "description": "The nightly backup job stops halfway when the archive disk is nearly full and leaves a partial file behind. Billing address form rejects postcodes that contain a space between the two halves on the delivery screen.",
 "component": "chain"
}
```

### `github:ch-3`

```json
{
 "id": "github:ch-3",
 "system": "github",
 "title": "Postcode space rejected",
 "description": "Billing address form rejects postcodes that contain a space between the two halves on the delivery screen.",
 "component": "chain"
}
```

### `jira:SUP-11`

```json
{
 "id": "jira:SUP-11",
 "system": "jira",
 "title": "Rotate API keys",
 "description": "Rotate the partner API keys before the quarterly audit deadline.",
 "component": "infra",
 "reporter": "user-70",
 "created": "2026-09-01",
 "links": [
  "https://wiki.example/team/runbook"
 ]
}
```

### `github:issue-811`

```json
{
 "id": "github:issue-811",
 "system": "github",
 "title": "Upgrade postgres minor version",
 "description": "Upgrade the postgres cluster to the latest minor release during the maintenance window.",
 "component": "infra",
 "reporter": "user-71",
 "created": "2026-09-03",
 "links": [
  "https://wiki.example/team/runbook"
 ]
}
```

### `jira:LK-1`

```json
{
 "id": "jira:LK-1",
 "system": "jira",
 "title": "Link form one",
 "component": "linkcomp",
 "created": "2026-01-05",
 "links": [
  "wiki.example/page#part"
 ]
}
```

### `trello:lk-2`

```json
{
 "id": "trello:lk-2",
 "system": "trello",
 "title": "Link form two",
 "component": "linkcomp",
 "created": "2026-01-06",
 "links": [
  "https://wiki.example/page"
 ]
}
```

### `github:lk-3`

```json
{
 "id": "github:lk-3",
 "system": "github",
 "title": "Link form three",
 "component": "linkcomp",
 "created": "2026-01-06",
 "links": [
  "https://wiki.example/page?utm=1"
 ]
}
```

### `jira:UN-1`

```json
{
 "id": "jira:UN-1",
 "system": "jira",
 "title": "Ошибка входа",
 "description": "Пользователи не могут войти в систему после обновления сертификата на сервере авторизации",
 "component": "auth-ru"
}
```

### `github:un-2`

```json
{
 "id": "github:un-2",
 "system": "github",
 "title": "Ошибка входа",
 "description": "Пользователи не могут войти в систему после обновления сертификата на сервере авторизации",
 "component": "auth-ru"
}
```

### `jira:PAY-700`

```json
{
 "id": "jira:PAY-700",
 "system": "jira",
 "title": "Refund emails sent twice (EU)",
 "description": "Shoppers in Europe get the VAT receipt mailed twice whenever a partial reimbursement is processed through the backoffice screen.",
 "component": "PAY",
 "reporter": "user-50",
 "created": "2026-10-10"
}
```

### `github:issue-700`

```json
{
 "id": "github:issue-700",
 "system": "github",
 "title": "Duplicate VAT receipt mail",
 "description": "A partial reimbursement processed through the backoffice screen mails the VAT receipt twice to shoppers in Europe.",
 "component": "payments-service",
 "reporter": "user-51",
 "created": "2026-10-11"
}
```

### `jira:M-1`

```json
{
 "id": "jira:M-1",
 "system": "jira",
 "title": "Reset link dies too soon",
 "description": "Password reset link expires after ninety seconds instead of thirty minutes because the token lifetime setting is read in the wrong unit.",
 "component": "accounts",
 "reporter": "user-80",
 "created": "2026-11-01"
}
```

### `trello:m-2`

```json
{
 "id": "trello:m-2",
 "system": "trello",
 "title": "Token lifetime unit mix-up",
 "description": "Password reset link expires after ninety seconds instead of thirty minutes because the token lifetime setting is read in the wrong unit.",
 "reporter": "user-81",
 "created": "2026-11-02"
}
```

### `github:n-1`

```json
{
 "id": "github:n-1",
 "system": "github",
 "title": "Checkout button unresponsive",
 "description": "Checkout button stays greyed out on tablets in landscape orientation until the basket is refreshed manually."
}
```

### `trello:n-2`

```json
{
 "id": "trello:n-2",
 "system": "trello",
 "title": "Checkout button unresponsive",
 "description": "Checkout button stays greyed out on tablets in landscape orientation until the basket is refreshed manually."
}
```
