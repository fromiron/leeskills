# First project, design notes

Goal: reach a newly created project's workspace.

- Sign up leads to Verify email. An invalid link leads to Link expired.
  Link expired offers Resend, which returns to Verify email.
- Successful verification opens the team picker. Choose a team to open New
  project. If there are no teams the picker shows an empty list with no actions.
- In New project enter a project name and choose Create to open the workspace.
  A name collision returns to the editable form with the entered name intact.

The approved design covers these transitions only. There are no recorded runs.
