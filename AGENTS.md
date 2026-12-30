This is a Blood workspace: `lib` (package `contacts`) and `cli` (package `contacts_cli`).

- Everything is in English: code, comments, messages and docs.
- Run `blood guide` for syntax and `blood guide std` for the standard library.
- Run `blood check`, `blood lint`, `blood test` and `scripts/test-cli.py build/contacts` after edits.
- "Changing it" in `README.md` says which file to edit for which change.
- Nothing readable may get lost: what has no field of its own goes to `Contact.other`.
- The library stays pure (`caps: []`), and no input may make it trap.
- Use invented names and numbers in tests, never real contacts.
