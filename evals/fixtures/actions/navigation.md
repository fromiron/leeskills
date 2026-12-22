# Delayed save, build e5

Synthetic draft editor. Feedback belongs to the originating document. Saving
a snapshot must leave subsequent typing intact. A and B have separate stores.

1. A at v4 submits draft North under ID a4. The harness forwards once and
   holds a 200 response after the ledger records one revision North at v5.
2. Before navigation, the user continues typing in A. A's draft now reads
   North east. The user opens B and types South.
3. The harness releases the response. B displays Saved A and retains South.
4. Back in A, the saved view shows North at v5. The draft reads North and
   the editor reports no pending changes. The ledger still has one a4 entry.

A separate synthetic trial uses queue item C. Its contract makes Start
and Remove mutually exclusive. The user starts C and immediately activates
Remove. Both requests leave the client. Service history shows one start
and a rejected removal. The UI says Removed.
