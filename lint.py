# Mechanical consistency checks over the guide wiki.
# Catches the class of error that keeps surviving human review: stale names,
# case-broken links, terms that were renamed in one place but not another.
import io
import os
import re
import glob
import sys
from collections import defaultdict

os.chdir(sys.argv[1] if len(sys.argv) > 1 else ".")
files = sorted(glob.glob("*.md"))
docs = {f: io.open(f, encoding="utf-8").read() for f in files}
on_disk = {f.lower(): f for f in os.listdir(".")}

issues = defaultdict(list)


def add(kind, f, line, msg):
    issues[kind].append((f, line, msg))


def lineno(text, pos):
    return text.count("\n", 0, pos) + 1


# 1. Internal links: bare wiki page names (no .md), target must exist with matching case.
# GitHub's wiki renderer 302-redirects `/wiki/Page.md` to raw.githubusercontent.com, so an
# internal link that keeps the .md extension lands the reader on unrendered markdown.
for f, s in docs.items():
    for m in re.finditer(r"\[[^\]]*\]\(([^)]+?)(#[^)]*)?\)", s):
        target = m.group(1)
        if not target or target.startswith(("http://", "https://", "mailto:", "#", "/")):
            continue
        if "/" in target:
            continue  # relative asset/image path, not a wiki page link
        if target.endswith(".md"):
            add("link-md-extension", f, lineno(s, m.start()),
                "%s -> drop the .md (GitHub wiki serves Page.md as raw markdown)" % target)
            target = target[:-3]
        candidate = target + ".md"
        if candidate not in on_disk.values():
            hit = on_disk.get(candidate.lower())
            if hit:
                add("link-case", f, lineno(s, m.start()), "%s -> should be %s" % (target, hit[:-3]))
            else:
                add("link-missing", f, lineno(s, m.start()), target)

# 2. Renamed identifiers that must not reappear anywhere.
BANNED = {
    r"\bcastValue\s*\(": "castValue() -> castToExpectedType()",
    r"\bsetLoaded\s*\(": "setLoaded() -> markLoaded()",
    r"\bgetObjectName\s*\(": "getObjectName() -> the objectName property",
    r"\bpreserveObjects\b": "preserveObjects was removed",
    r"\bisRedirect\b": "isRedirect -> redirect",
    r"\bresultIsArray\s*\(": "resultIsArray() -> resultIsList()",
    r"\bexecuteIsArray\s*\(": "executeIsArray() -> executeIsList()",
    r"[Aa]rray/[Ll]ist": "array/list -> array or list",
    r"[Ll]ist/[Aa]rray": "list/array -> array or list",
    r"[Oo]bject/[Dd]ictionary": "object/dictionary -> object or dictionary",
    r"\bWAITING_FOR_USER\b": "WAITING_FOR_USER -> WAITING_FOR_PASSPORT",
    r"NewgroundsIO\.models\.Base": "base classes live at NewgroundsIO.*, not .models.*",
    r"\bEvent\.log\b(?!Event)": "Event.log -> Event.logEvent",
    r"\bCloudSave\.clear\b(?!Slot)": "CloudSave.clear -> CloudSave.clearSlot",
    r"Gateway\.getDateTime\b": "Gateway.getDateTime -> Gateway.getDatetime",
    r"NewgroundsIO\.core\b": "NewgroundsIO.core -> NewgroundsIO.Core",
}
for f, s in docs.items():
    for pat, msg in BANNED.items():
        for m in re.finditer(pat, s):
            ctx = s[max(0, m.start() - 140) : m.start() + 140].replace("\n", " ")
            # Skip deliberate references: "this used to be called X", "do not add X".
            if re.search(
                r"older revision|earlier version|an earlier|used to|was previously"
                r"|instead of|do not add|do not use|never use|not intended"
                r"|NOT `|not `|-> ",
                ctx,
                re.I,
            ):
                continue
            add("stale-name", f, lineno(s, m.start()), msg)

# 3. Result classes must carry the Result suffix in namespace paths.
for f, s in docs.items():
    for m in re.finditer(r"models\.results\.[A-Za-z]+\.([a-z][A-Za-z]*)\b", s):
        if not m.group(1).endswith("Result"):
            add("result-suffix", f, lineno(s, m.start()), m.group(0))

# 4. Callback-taking methods should document thisArg.
for f, s in docs.items():
    for m in re.finditer(r"^#{2,4} (\w+)\(([^)]*)\)\s*$", s, re.M):
        name, args = m.group(1), m.group(2)
        if "callback" in args and "thisArg" not in args:
            add("missing-thisArg", f, lineno(s, m.start()), "%s(%s)" % (name, args))

total = sum(len(v) for v in issues.values())
for kind in sorted(issues):
    print("\n%s (%d)" % (kind.upper(), len(issues[kind])))
    for f, ln, msg in sorted(issues[kind]):
        print("  %-34s :%-5s %s" % (f, ln, msg))

print("\n%d issue(s) across %d file(s)" % (total, len(files)))
sys.exit(1 if total else 0)
