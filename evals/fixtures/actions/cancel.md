# Start and cancel, build j9

Synthetic queue. Each trial begins with one queued operation. A committed
cancellation is final. Once a job starts, the service refuses to cancel it.
Check status at most twice within the local two-second recovery window.
All state below is from the retained primary history unless specified.

| Trial | Order | UI |
|---|---|---|
| Q1 | cancel confirmed, delayed previous queued snapshot arrives, final state cancelled, zero starts | toast changes from Cancelled to Could not cancel |
| Q2 | start committed, cancel refused, job completes once | Completed, link to the job |
| Q3 | cancel committed, response hidden, first read times out, second read returns cancelled at 1.2 s, zero starts | Cancelled |
| Q4 | cancellation reply lost, status reads time out, no final history supplied | still polling after 12 reads in 8 s |
