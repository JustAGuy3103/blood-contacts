#!/usr/bin/env python3
"""Checks the `contacts` program against vobject, an independent vCard library.

Usage: scripts/test-cli.py build/contacts    (needs the Python package vobject)
"""
import csv
import json
import pathlib
import random
import subprocess
import sys
import tempfile
import time

import vobject

PROGRAM = str(pathlib.Path(sys.argv[1]).resolve())
COUNT = 300
random.seed(1)
passed = failed = 0


def check(name, ok, detail=""):
    global passed, failed
    if ok:
        passed += 1
    else:
        failed += 1
        print(f"FAIL {name} {str(detail)[:600]}")


def run(*args):
    return subprocess.run([PROGRAM, *map(str, args)], capture_output=True, text=True, timeout=60)


def word(least=1):
    alphabet = "abcXYZ äöüß é 漢字 🙂 ,;:\\\"'^=.-_ 0123"
    text = "".join(random.choice(alphabet) for _ in range(random.randint(least, 60))).strip()
    return text or "x"


def make_card(i):
    """Returns the vobject card and what it says."""
    want = {
        "name": f"{word()} {i}", "family": word(), "given": word(), "company": word(), "note": f"{word()}\n{word()}",
        "phones": [(f"+49 171 {i:05}{n}", kind) for n, kind in enumerate(random.sample(["cell", "home", "work", "fax"], random.randint(0, 3)))],
        "emails": [f"user{i}.{n}@example.org" for n in range(random.randint(0, 2))],
        "street": word(), "city": word(),
    }
    card = vobject.vCard()
    card.add("fn").value = want["name"]
    card.add("n").value = vobject.vcard.Name(family=want["family"], given=want["given"])
    card.add("org").value = [want["company"]]
    card.add("note").value = want["note"]
    for number, kind in want["phones"]:
        tel = card.add("tel")
        tel.value, tel.type_param = number, kind.upper()
    for address in want["emails"]:
        card.add("email").value = address
    card.add("adr").value = vobject.vcard.Address(street=want["street"], city=want["city"])
    return card, want


def from_json(c):
    return {
        "name": c["name"], "family": c["family"], "given": c["given"], "company": c["company"], "note": c["note"],
        "phones": [(p["value"], p["label"]["kinds"][0]) for p in c["phones"]], "emails": [e["value"] for e in c["emails"]],
        "street": c["addresses"][0]["street"], "city": c["addresses"][0]["city"],
    }


def from_vobject(c):
    return {
        "name": c.fn.value, "family": c.n.value.family, "given": c.n.value.given, "company": c.org.value[0], "note": c.note.value,
        "phones": [(t.value, t.type_param.lower()) for t in c.contents.get("tel", [])], "emails": [e.value for e in c.contents.get("email", [])],
        "street": c.adr.value.street, "city": c.adr.value.city,
    }


with tempfile.TemporaryDirectory() as folder:
    folder = pathlib.Path(folder)
    cards = [make_card(i) for i in range(COUNT)]
    source = folder / "source.vcf"
    source.write_bytes("".join(card.serialize() for card, _ in cards).encode())

    done = run("convert", source, "--output", folder / "out.json")
    check("vobject to JSON", done.returncode == 0 and "warning" not in done.stderr, done.stderr)
    for (_, want), got in zip(cards, json.loads((folder / "out.json").read_text())):
        check("read a vobject card", from_json(got) == want, (want, from_json(got)))

    run("convert", source, "--output", folder / "out.vcf")
    again = list(vobject.readComponents((folder / "out.vcf").read_bytes().decode()))
    check("vobject finds every card", len(again) == COUNT, len(again))
    for (_, want), got in zip(cards, again):
        check("vobject reads our card", from_vobject(got) == want, (want, from_vobject(got)))

    run("convert", folder / "out.vcf", "--v4", "--output", folder / "v4.vcf")
    run("convert", folder / "v4.vcf", "--output", folder / "back.vcf")
    check("3.0 to 4.0 and back changes nothing", (folder / "back.vcf").read_bytes() == (folder / "out.vcf").read_bytes())
    check("4.0 is announced", b"VERSION:4.0" in (folder / "v4.vcf").read_bytes())

    run("convert", source, "--output", folder / "out.csv")
    with open(folder / "out.csv", newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    check("CSV rows", [(r["Name"], r["Note"]) for r in rows] == [(w["name"], w["note"]) for _, w in cards])

    done = run("convert", source, source, "--merge", "--output", folder / "merged.vcf")
    check("merging the same file twice", f"wrote {COUNT} contacts" in done.stderr and f"{COUNT} duplicates" in done.stderr, done.stderr)
    check("merging the same file twice adds nothing", (folder / "merged.vcf").read_bytes() == (folder / "out.vcf").read_bytes())

    done = run("list", source)
    check("list", done.returncode == 0 and len(done.stdout.splitlines()) == COUNT)

    before = (folder / "out.csv").read_bytes()
    done = run("convert", source, "--output", folder / "out.csv")
    check("existing files are kept", done.returncode == 2 and (folder / "out.csv").read_bytes() == before, done.stderr)
    check("--force replaces them", run("convert", source, "--force", "--output", folder / "out.csv").returncode == 0)
    (folder / "text.vcf").write_text("hello\n")
    for name, args in {
        "missing file": ["list", folder / "missing.vcf"], "no file": ["list"], "not a vCard": ["list", folder / "text.vcf"],
        "unknown format": ["convert", source, "--output", folder / "x.txt"],
        "wrong country": ["convert", source, "--merge", "--country", "DE", "--output", folder / "x.vcf"],
    }.items():
        done = run(*args)
        check(name, done.returncode == 2 and done.stderr and not (folder / "x.vcf").exists(), done)

    big = folder / "big.vcf"
    big.write_text("".join(f"BEGIN:VCARD\r\nVERSION:3.0\r\nFN:Person {i}\r\nTEL:+49171{i:07}\r\nEND:VCARD\r\n" for i in range(5000)))
    started = time.monotonic()
    done = run("convert", big, big, "--merge", "--output", folder / "small.vcf")
    seconds = time.monotonic() - started
    check("10000 contacts", "wrote 5000 contacts" in done.stderr and seconds < 20, (done.stderr, seconds))
    print(f"10000 contacts merged in {seconds:.1f} s")

print(f"passed={passed} failed={failed}")
sys.exit(1 if failed else 0)
