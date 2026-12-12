# Notes: the vanishing path

"I" is the participant. "The assistant" is the AI coding assistant that worked with me. Everything here
is made up.

## 1. How an unknown outcome is resolved

By asking the service, before anything is sent. Every item has a key made from the item itself: the
batch's name and the customer number. The service stores the key with the notice, so it can be asked
how many notices it holds under that key.

When the 7th item "timed out", I said what the sender knew about it: nothing, it doesn't know if
item 7 was done. So it is marked unknown, and on the resume the sender asks first. From
`logs/resume-run.txt`:

    asked about notices-dec/CUST-0107 (try 1 of 3)  ->  found 1
    notices-dec/CUST-0107 was already stored. It will NOT be sent again.

There are three answers, and each leads somewhere different:

- **found 1:** it was done. It is not sent again.
- **found 0:** it was not done. It joins the items to send.
- **found 2 or more:** a duplicate already exists. The sender stops and sends nothing.

The same batch was run both ways, with the item stored and with it not stored. The sender's first
report was identical in the two. Both resumes ended with exactly ten notices and no duplicate.

## 2. What happens if resolving it fails

The sender stops and tells a person. It does not guess. That was my answer when asked, and when asked
whether it should still send the three items known to be missing, I chose that it should send nothing.

A lookup changes nothing, so it is tried three times. After that:

    The service could not say whether notices-dec/CUST-0107 exists. STOPPED. Nothing was sent, not even the items known to be missing.

The item stays unknown. It is not sent again and not skipped. The record shows the service held the
same seven notices after that resume as before it. When the service answered again, a second resume
finished the batch.

The cost: three customers who could have had their notice waited for a person.

## 3. The design choice that mattered most

The three states. An item is confirmed done, confirmed not done, or unknown. Of the choices we made, I
picked this one, because unknown is its own answer.

With only two states, the 7th item has to be called one or the other. Call it done, and a customer may
never get the notice. Call it not done, and it is sent again. The careless retry in the record does the
second to the whole batch, and the service ends with 17 notices where there should be 10.

The clearest case is the fault on the last item. The service had stored all ten. The sender still
reported one unknown and said NOT COMPLETE. Asked whether it was wrong to, I said no: it didn't know
item 10 was done.
