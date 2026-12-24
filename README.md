# pakul

pakul is a Python utility that inspects archives for entry dedupe issues and returns a precise exit code.

pakul - entry dedupe for archives, in Python

## More docs

- [Usage](./USAGE.md)
- [Design](./DESIGN.md)

## Running it

```sh
python -m pakul sample.zip
```

From code:

```python
from main import run

code = run(["--fail-fast", "sample.zip"])
raise SystemExit(code)
```

Exit codes: 0 clean, 1 findings, 2 unreadable input.

## Motivation

The short version: a small archive can expand to a huge size (decompression bombs). Also, ZIP file names have no fixed encoding unless the UTF-8 flag is set.

## Getting it

```sh
pip install git+https://github.com/gomyx/pakul
```

Single file, standard library only. Works on Python 3.10 or newer.

## What it catches

- Tar stores Unix permissions and owners that zip usually does not.
- Entries with ../ in the name can write outside the target directory (zip slip).
- The central directory at the end of a zip is the authoritative index.
- Timestamps in zip have two-second resolution and no time zone.

## Flags

| Option | Effect |
|---|---|
| `--silent` | suppress output; rely on the exit code |
| `--write` | save a repaired copy as <input>.fixed |
| `--format ndjson` | one JSON object per finding |
| `--limit N` | inspect at most N entrys |

## Known gaps

Only the common dialects are covered; exotic ones are reported as unknown.

## Questions

**Will it modify my archives?**
No. `--write` creates a separate file and leaves the original alone.

**Does it work in pipelines?**
That is the main use. Check the exit code, or parse the ndjson.

**Why one file?**
So it can be vendored into a repo and reviewed in a few minutes.

**How big can inputs be?**
Inputs are processed entry by entry, so size is bounded by disk, not memory.


## Helping out

Bug reports with a tiny reproducing entry get fixed first.

## Notes on archives

A small archive can expand to a huge size (decompression bombs). ZIP file names have no fixed encoding unless the UTF-8 flag is set. Tar stores Unix permissions and owners that zip usually does not. Entries with ../ in the name can write outside the target directory (zip slip). The central directory at the end of a zip is the authoritative index. Timestamps in zip have two-second resolution and no time zone.

## Sample output

```
pakul [repair] entry #1: a small archive can expand to a huge size (decompression bom
pakul [repair] entry #2: ZIP file names have no fixed encoding unless the UTF-8 flag 
pakul [note] entry #3: tar stores Unix permissions and owners that zip usually does
pakul [note] entry #4: entries with ../ in the name can write outside the target di
pakul [pass] entry #5: the central directory at the end of a zip is the authoritati
pakul [repair] entry #6: timestamps in zip have two-second resolution and no time zon
pakul [pass] entry #7: a small archive can expand to a huge size (decompression bom
pakul [note] entry #8: ZIP file names have no fixed encoding unless the UTF-8 flag 
```

## Tests

Each rule has a fixture under tests/ and an expected report; the runner diffs them exactly. A fixed bug gets a new fixture.

## Choices made

Output is ordered and reproducible. Strict by default, with flags to loosen. Flags only, no config file.

## History

- main: work in progress.
