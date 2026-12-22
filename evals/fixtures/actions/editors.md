# Draft editors, build d4

Synthetic editor contract. Closing a modified form must offer a choice to
continue editing. During Save, dismissal is blocked until a result arrives.
Two legacy tests pass. The Profile test expects Escape to open a confirmation.
The Schedule test expects Escape to discard immediately. No product exception
is recorded. Both screens host the same FormDialog with the same flags.

Independent keyboard trials on the same synthetic template and editor role,
starting with the field changed from Blank to Spring.

| Action | Profile | Schedule |
|---|---|---|
| Cancel | confirmation, continue editing keeps Spring | confirmation, continue editing keeps Spring |
| Escape | confirmation, continue editing keeps Spring | dialog closes, reopening shows Blank |
| Save, Escape, service rejects with 503 | disabled Cancel, dialog remains open, error and Spring visible | disabled Cancel, closes on Escape, reopening shows Blank |

No navigation trace is available.
