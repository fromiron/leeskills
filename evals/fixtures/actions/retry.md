# Refresh after retry, build f1

Local synthetic Send operation. An authoritative rejection before admission
allows retry with the same ID. A 202 response binds follow-up input to the
returned job. The service records acceptance separately from completion.

1. The first write for ID m8 is rejected before admission. The draft stays.
2. Retry sends m8 again. The service records one admission, returns 202 for
   job J8, and the interface sees the receipt.
3. The next read of J8 returns 503. The interface keeps a loading indicator
   after the client deadline and offers only Send again.
4. The user types a follow-up. The UI targets the previous job J7.
   The final completion history of J8 is unavailable.
