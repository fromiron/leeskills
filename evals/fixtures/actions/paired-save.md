# Saved notes, revision p6

Local synthetic project P. Header and Drawer use the same SaveNote form.
Both allow Save with the same options. One user confirmation must create one
note. Historical requests are retained by logical ID. Run each path from
empty storage, same editor and keyboard, desktop layout.

| Source | Header | Drawer |
|---|---|---|
| Walk W, first confirmation | submitted h1, reply received, one new note shown | submitted d1, timeout, Retry offered |
| Walk W, after accepting the offered recovery | no action offered | one click sent d2, one new note shown |
| Complete service ledger L after the walk | h1 created n1 | d1 created n2 before timeout, d2 created n3 |
| Earlier build p5 | no run | one note after retry |

For both trials the local harness forwarded each outbound request once.
A lookup by ID is read-only and includes completed writes. No other input
method has been exercised.
