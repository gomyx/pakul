"""pakul: pin digest.

Reads a Dockerfile and checks that every ``FROM`` image is pinned by digest.
``pass``: pinned (``image@sha256:<64 hex>``), ``scratch``, an earlier stage
name, or any instruction other than FROM. ``note``: a base image with only a
tag (or none), or a variable such as ``${BASE}`` that cannot be checked.
``repair``: pinned, but the digest has upper-case hex; --write lower-cases it.

>>> instructions("FROM a:1 \\\\\\n  AS b\\n# c\\nRUN x \\\\\\n && y\\n")
['FROM a:1 AS b', 'RUN x && y']
>>> d = "sha256:" + "a" * 64
>>> check("FROM alpine:3.20@" + d, [])
('pass', 'FROM alpine:3.20@sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa')
>>> check("FROM alpine:latest", [])[0]
'note'
>>> check("FROM ${BASE}", [])[0]
'note'
>>> check("FROM scratch", [])[0]
'pass'
>>> check("FROM build AS final", ["build"])[0]
'pass'
>>> check("FROM x@sha256:" + "A" * 64, [])[0]
'repair'
>>> check("RUN echo hi", [])[0]
'pass'
>>> import tempfile, os
>>> p = os.path.join(tempfile.mkdtemp(), "Dockerfile")
>>> _ = open(p, "w").write("FROM node:20 AS build\\nRUN make\\nFROM build\\nFROM y@sha256:" + "B" * 64 + "\\n")
>>> run([p])
pakul [note] instruction #1: FROM node:20 AS build
pakul [pass] instruction #2: RUN make
pakul [pass] instruction #3: FROM build
pakul [repair] instruction #4: FROM y@sha256:BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB
1
>>> run(["--format", "ndjson", "--limit", "1", p])
{"instruction": 1, "status": "note", "text": "FROM node:20 AS build"}
1
>>> run(["--write", "--silent", p])
1
>>> open(p + ".fixed").read().splitlines()[3][-8:]
'bbbbbbbb'
>>> run([])
2
"""
import json
import re
import sys

VERSION = "0.3.6"
USAGE = "usage: pakul [--format ndjson] [--silent] [--limit N] [--write] FILE"
DIGEST = re.compile(r"@sha256:([0-9A-Fa-f]{64})$")


def instructions(text):
    """Logical instructions: comments dropped, backslash continuations joined."""
    out, cur = [], ""
    for line in text.splitlines():
        if not cur and (not line.strip() or line.lstrip().startswith("#")):
            continue
        if line.rstrip().endswith("\\"):
            cur += line.rstrip()[:-1].strip() + " "
            continue
        out.append((cur + line.strip()).strip())
        cur = ""
    if cur.strip():
        out.append(cur.strip())
    return out


def check(ins, stages):
    """Return (status, fixed_instruction). stages collects stage names seen so far."""
    m = re.match(r"(?i)FROM\s+(?:--\S+\s+)*(\S+)(?:\s+AS\s+(\S+))?", ins)
    if not m:
        return "pass", ins
    image, name = m.group(1), m.group(2)
    known = image in stages or image.lower() == "scratch"
    if name:
        stages.append(name)
    if known:
        return "pass", ins
    d = DIGEST.search(image)
    if d:
        fixed = ins.replace(d.group(1), d.group(1).lower())
        return ("pass" if fixed == ins else "repair"), fixed
    return "note", ins


def run(argv):
    """Check the inputs named in argv and return an exit code."""
    silent = write = as_json = False
    limit = None
    paths = []
    args = list(argv)
    while args:
        a = args.pop(0)
        if a == "--silent":
            silent = True
        elif a == "--write":
            write = True
        elif a == "--format":
            if not args or args.pop(0) != "ndjson":
                print("pakul: --format only supports ndjson", file=sys.stderr)
                return 2
            as_json = True
        elif a == "--limit":
            try:
                limit = int(args.pop(0))
                assert limit > 0
            except (IndexError, ValueError, AssertionError):
                print("pakul: --limit needs a positive integer", file=sys.stderr)
                return 2
        elif a.startswith("--"):
            print("pakul: unknown flag " + a, file=sys.stderr)
            return 2
        else:
            paths.append(a)
    if len(paths) != 1:
        print(USAGE, file=sys.stderr)
        return 2
    try:
        text = sys.stdin.read() if paths[0] == "-" else open(paths[0], encoding="utf-8").read()
    except (OSError, UnicodeDecodeError) as exc:
        print("pakul: cannot read input: %s" % exc, file=sys.stderr)
        return 2
    stages, fixed, findings = [], [], 0
    for n, ins in enumerate(instructions(text)[:limit], 1):
        status, new = check(ins, stages)
        fixed.append(new)
        findings += status != "pass"
        if silent:
            continue
        if as_json:
            print(json.dumps({"instruction": n, "status": status, "text": ins[:70]}))
        else:
            print("pakul [%s] instruction #%d: %s" % (status, n, ins[:70]))
    if write and paths[0] != "-":
        with open(paths[0] + ".fixed", "w", encoding="utf-8") as out:
            out.write("".join(f + "\n" for f in fixed))
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(run(sys.argv[1:]))
