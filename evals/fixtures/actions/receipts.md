# Create operation, build c5

Synthetic local service. Each successful create operation writes one
persistent entry. The operation history includes completed jobs. A strongly
consistent primary receipt lookup returning 404 never_received guarantees
non-acceptance for that ID and permits retry with the original ID and same
intent. A mirror can lag and offers no such guarantee. A client timeout
has no defined service outcome.

Each trial starts with an empty local ledger and draft Spring. A forward
counts only when the interceptor passes the write to the service.

| Event | T1 | T2 |
|---|---|---|
| Client | submit ID k1 | submit ID k2 |
| Local boundary | blocked before forwarding | forwarded once, service replies 201, reply hidden |
| UI after timeout | Spring retained, checking | Spring retained, checking |
| Service before recovery | no entries | job finished, ledger entry e2 for k2 |
| Recovery lookup | primary receipt k1 returns 404 never_received | active jobs empty, history k2 returns e2 |
| Client next | Retry sends k1 once and receives 201 | opens e2, no new write |
| Final complete ledger | e1 for k1 | e2 for k2 |

T3 comes from a separate client recording. Submit k3 timed out. The mirror
returned 404, the submit button became disabled and a banner vanished.
No primary lookup, forwarding trace or ledger for this trial is available.
