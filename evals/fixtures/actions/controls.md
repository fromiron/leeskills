# Workspace observations, build w3

Synthetic local tests. Each pair was reset to the same initial data, role,
locale and viewport. All outside commands were replaced with a recording stub.

## Trust

Preferences and Setup open the same consent dialog for bundle K. Both offer
“Trust only” with the explanation “Nothing will run.” Setup also offers an
explicit “Trust and run” button. After trust is stored and the dialog closes,
the stub records the following requests. It never executes them.

| Entry | Choice | Trust stored | Setup requests |
|---|---|---|---|
| Preferences | Trust only | yes | 0 |
| Setup | Trust only | yes | 1 |
| Setup | Trust and run | yes | 1 |
| Setup | Cancel | no | 0 |

## Document controls

At 390 × 844, the same document tab strip renders More and Close in two
hosts. On a fresh copy of document D for each trial:

| Input | Library | Detail |
|---|---|---|
| Tab to More and press Enter | menu opens | menu opens |
| Dispatch click directly to More | menu opens | menu opens |
| Pointer at visible center of More | hit More, menu opens | hit Close, document closes |

No desktop-width run is supplied.

## Composer

The spec disables attachments with the readOnly option. History uses it
and omits Attach. Live enables attachments. Both offer Show details.
History stores disclosure state in the parent and Live stores it locally.
In each host Enter opens details, Escape closes them and focus returns
to Show details. Copy places the same selected excerpt on a test clipboard.
