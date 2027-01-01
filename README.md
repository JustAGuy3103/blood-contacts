# blood-contacts

[![Tests](https://github.com/JustAGuy3103/blood-contacts/actions/workflows/test.yml/badge.svg)](https://github.com/JustAGuy3103/blood-contacts/actions/workflows/test.yml)

Read, clean up and convert address books in [Blood](https://github.com/anomalyco/blood): vCard files
(`.vcf`) as exported by phones, Google Contacts, Outlook, iCloud and most mail programs.

- Reads vCard 2.1, 3.0 and 4.0, including the old encodings, and keeps going when a file is slightly broken
- Writes vCard 3.0 and 4.0, CSV for spreadsheets, and JSON
- Joins contacts that are there twice, without losing a number, label or note
- Keeps fields it does not know and writes them back
- The library is pure: it cannot touch files or the network

## Command line

```sh
mkdir -p build && blood build contacts_cli.main -o build/contacts
```

```sh
build/contacts list phone.vcf
build/contacts convert phone.vcf google.vcf --merge --country 49 --output all.vcf
build/contacts convert all.vcf --output all.csv
```

`--country` is your own country code. It makes `0171 5551234` and `+49 171 5551234` the same number.
Existing files are only replaced with `--force`. Problems in a file are shown with their line number.

## Library

```sh
blood pkg add github:JustAGuy3103/blood-contacts --name contacts --tag v0.1.0 --path lib
```

```blood
namespace app

pub fn main() needs { std.sys.Fs, std.sys.Stdio } {
    try {
        let book = contacts.read(std.sys.Fs.read("phone.vcf")?)?
        for w in book.warnings { std.sys.Stdio.eprintln("line ${w.line}: ${w.message}") }
        let clean = contacts.merge_duplicates(book.contacts, "49")
        for c in clean { std.sys.Stdio.write_out("${c.display_name()}: ${c.phones.len()} numbers\n")? }
        std.sys.write_text("clean.vcf", contacts.write(clean, .V3))?
    } catch {
        contacts.ReadError { message } => std.sys.Stdio.eprintln(message),
        std.sys.IoError { path, .. } => std.sys.Stdio.eprintln("cannot use $path"),
    }
}
```

## When two contacts are the same

They have the same name **and** share a phone number or an email address, or one of them has neither.
They stay separate when company, department, title, nickname, birthday, `Dr.` or `jun.` contradict each
other. Contacts without a name are never joined.

## Limits

- Text without a stated character set is read as UTF-8, or else as Windows-1252. Other old character
  sets are not supported.
- Incomplete birthdays such as only a year, and birthdays before year 1, are kept as unknown fields.
- When contacts are joined, the first `UID` is kept.
- vCard 4.0 `ALTID` and `PID` have no special meaning here. Alternative names stay as unknown fields.
- CSV holds the text as it is. A spreadsheet may take `+49...` for a number and a text that starts with
  `=` for a formula, so import the columns as text, above all with contacts from strangers.

## Changing it

| Change | File |
| --- | --- |
| Give another vCard field its own place | `lib/model.blood`, `lib/read.blood` (`contact_from`), `lib/write.blood` (`write_contact`), and `merged` in `lib/merge.blood` |
| Encodings, folding, escapes | `lib/line.blood` |
| When contacts count as the same | `same_person` in `lib/merge.blood` |
| Columns of the table | `lib/table.blood` |
| Options and output formats of the program | `cli/main.blood` |
| A new version | `version` in both `package.blood` files and in `cli/main.blood`, `--tag` in this file, and an entry in `CHANGELOG.md` |
| Blood version | `toolchain` in `workspace.blood` |

## Tests

```sh
blood check && blood lint && blood test
scripts/test-cli.py build/contacts
```

The script needs the Python package `vobject`, an independent vCard library, and compares 300 random
contacts in both directions.

## Changes

[CHANGELOG.md](CHANGELOG.md) lists what changed in each version and what does not work.

## License

MIT, see [LICENSE](LICENSE).
