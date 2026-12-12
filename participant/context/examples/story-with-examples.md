# Borrowing books from the library

As a library member, I want to borrow books and renew them, so that I can read them at home.

Everything on this page is made up: the library, the members, the dates and the amounts.

## Rules

The rules are complete without the examples. An example shows a rule at work with exact numbers; it never adds
to a rule.

1. A member may have at most 5 books on loan at one time. A request that would take the member over 5 is refused in full.
2. A loan lasts 21 days. The day of borrowing is not counted, so the book is due 21 days after it. A book returned on or before its due date is on time; each day after that is one day late.
3. A loan may be renewed once, unless another member has reserved the book. A renewal moves the due date 21 days later. An overdue loan cannot be renewed. A loan is overdue from the day after its due date.
4. A member who owes more than 10.00 in fines may not borrow. Fines are counted in hundredths, so the next amount above 10.00 is 10.01.

Not on this page: how a late day becomes a fine; the currency of the amounts; whether a fine, or a reservation
made after a renewal, changes that renewal; whether a member with an overdue book may borrow; whether a
reserved book may be borrowed; what happens when a due date falls on a day the library is closed; and whether
a returned book may be borrowed again at once. Those are decided elsewhere.

## Examples

"Example 1.2" is the second example for rule 1. The "Shows" line says what the example makes clear that the
rule's words alone might not: a value, a boundary or a failure.

Unless an example says otherwise, the member owes nothing in fines and no other member has reserved the book.

### Example 1.1 (for rule 1)

Shows: boundary. The fifth book is allowed; "at most 5" includes 5.

```
Given a member has 4 books on loan
When the member asks to borrow 1 more book
Then the member has 5 books on loan
```

### Example 1.2 (for rule 1)

Shows: failure. Asking for 2 books with room for 1 leaves the member with 4 books, not 5.

```
Given a member has 4 books on loan
When the member asks to borrow 2 more books
Then the member still has 4 books on loan
```

### Example 2.1 (for rule 2)

Shows: boundary. A book borrowed on 1 March is due on 22 March, and that day is still on time.

```
Given a book was borrowed on 1 March
When the member returns it on 22 March
Then the return is on time
```

### Example 2.2 (for rule 2)

Shows: failure. 23 March is the first late day, and counts as 1 day late.

```
Given a book was borrowed on 1 March
When the member returns it on 23 March
Then the return is 1 day late
```

### Example 3.1 (for rule 3)

Shows: value. Renewing 2 days early still gives the full 21 days from the old due date.

```
Given a loan is due on 22 March
And the loan has been renewed 0 times
When the member renews it on 20 March
Then the loan is due on 12 April
```

### Example 3.2 (for rule 3)

Shows: boundary. The due date itself, 22 March, is the last day to renew; 23 March is too late.

```
Given a loan is due on 22 March
And the loan has been renewed 0 times
When the member asks to renew it on <day>
Then the renewal is <outcome>
```

| day | outcome |
|---|---|
| 22 March | allowed |
| 23 March | refused |

### Example 4.1 (for rule 4)

Shows: boundary. A fine of exactly 10.00 does not stop a loan; 10.01 does.

```
Given a member owes <fine> in fines
And the member has 0 books on loan
When the member asks to borrow 1 book
Then the loan is <outcome>
```

| fine | outcome |
|---|---|
| 10.00 | allowed |
| 10.01 | refused |
