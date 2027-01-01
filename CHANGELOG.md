# Changelog

Newest version first. Each version lists what changed and what does not work.

## Unreleased

### Changed

- The project is pinned to Blood 0.0.30, because that version refuses projects with an older pin. The
  library itself is the same as in 0.1.0.

## 0.1.0 (2026-12-30)

The first release: read, clean up and convert vCard address books.

### Does not work

- Old character sets other than Windows-1252, if the file does not say which one it uses.
- Incomplete birthdays, such as only a year, and birthdays before year 1. They are kept as unknown fields.
- `ALTID` and `PID` of vCard 4.0. Alternative names stay as unknown fields.
- Keeping every `UID` when contacts are joined. Only the first one is kept.
- Protection against formulas in CSV files: a spreadsheet may run a text that starts with `=`. Import the columns
  as text.
- Building a checkout of this version with Blood 0.0.30, because of its pin. Use the branch `main`. As a dependency
  (`blood pkg add`) the library works with Blood 0.0.28 and 0.0.30.
