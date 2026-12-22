# Name editor, build r8

Synthetic local service. Header and Sidebar open the same RenameDialog for
project P. The owner requires explicit resolution if a newer revision exists.
Both callers enable Save with the same permissions and options. A successful
rename writes one new revision. A 409 revision_conflict or 404 target_gone
on this endpoint rejects the write. The latter confirms deletion.

Isolated trials, reset to title First at v1. Keyboard, desktop, editor role.
In each trial the first tab opens the dialog at v1 and types Mine. Another
tab commits Theirs at v2 before the first tab activates Save.

| Trace | Caller | Handler input | Service response | Authoritative read | First tab |
|---|---|---|---|---|---|
| H | Header | current store version v2 | 200 applied | Mine v3 | dialog closed |
| S | Sidebar | version v1 captured on opening | 409 revision_conflict | Theirs v2 | confirmation ends, latest title and Mine still visible |
| D | Sidebar, second tab deletes P after v2 | captured v1 | 404 target_gone | tombstone for P | checking forever, draft Mine, Replace enabled |
