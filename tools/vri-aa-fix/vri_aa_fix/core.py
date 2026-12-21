"""Find and correct U+102B / U+102C in VRI Myanmar-script XML, nothing else."""
import re
from pathlib import Path
from collections import defaultdict

from .rules import INFERRED, PROVISIONAL, EXCEPTIONS, RULES, default_rule, top_letter_rule

TALL, SHORT = "\u102b", "\u102c"
CONS = "\u1000-\u1021\u103f"
# kinzi? base (virama consonant)* medials* ေ? then one aa not followed by another aa
CLUSTER = re.compile(
    r"(?P<kinzi>\u1004\u103a\u1039)?(?P<base>[%s])(?P<stack>(?:\u1039[%s])*)"
    r"(?P<med>[\u103b-\u103e]*)(?P<e>\u1031)?(?P<aa>[\u102b\u102c])(?![\u102b\u102c])" % (CONS, CONS)
)


def context_label(m):
    """Name the context of a match, e.g. plain/ဒေ, stack/က္ခ, medial/ခ, kinzi/ခ."""
    kinzi, base, stack, med, e = (m.group(k) or "" for k in ("kinzi", "base", "stack", "med", "e"))
    ee = "\u1031" if e else ""
    if med and not stack and not kinzi:
        return f"medial/{base}{med}{ee}"
    if med:
        return f"medial-stack/{base}{stack}{med}{ee}"
    if kinzi and not stack:
        return f"kinzi/{base}{ee}"
    if kinzi:
        return f"kinzi-stack/{base}{stack}{ee}"
    if stack:
        return f"stack/{base}{stack}{ee}"
    return f"plain/{base}{ee}"


def lookup(label, include_provisional=False, include_inferred=False):
    """Return (form, status, note) or None when the context has no active rule."""
    r = RULES.get(label) or default_rule(label) or top_letter_rule(label)
    if r is None:
        return None
    form, status, note = r
    if status == PROVISIONAL and not include_provisional:
        return None
    if status == INFERRED and not include_inferred:
        return None
    return form, status, note


def read_text(path):
    """Decode a UTF-16 file exactly; return (text, had_bom, raw_bytes)."""
    raw = Path(path).read_bytes()
    if raw[:2] == b"\xff\xfe":
        enc, body, bom = "utf-16-le", raw[2:], True
    elif raw[:2] == b"\xfe\xff":
        enc, body, bom = "utf-16-be", raw[2:], True
    else:
        enc, body, bom = "utf-16-le", raw, False
    text = body.decode(enc)
    if (b"\xff\xfe" if bom and enc == "utf-16-le" else b"\xfe\xff" if bom else b"") + text.encode(enc) != raw:
        raise ValueError(f"{path}: not byte-exact round trip")
    return text, enc, bom


def write_bytes(text, enc, bom):
    bom_b = (b"\xff\xfe" if enc == "utf-16-le" else b"\xfe\xff") if bom else b""
    return bom_b + text.encode(enc)


def scan(text, include_provisional=False, include_inferred=False):
    """Yield (offset, label, old, new_or_None, status, note) for every aa."""
    for m in CLUSTER.finditer(text):
        label = context_label(m)
        old = m.group("aa")
        rule = lookup(label, include_provisional, include_inferred)
        if rule and any(text.endswith(x, 0, m.start()) for x in EXCEPTIONS.get(label, ())):
            rule = None
        if rule is None:
            yield m.start("aa"), label, old, None, None, None
            continue
        form, status, note = rule
        want = TALL if form == "tall" else SHORT
        yield m.start("aa"), label, old, (want if want != old else None), status, note


def correct(text, include_provisional=False, include_inferred=False):
    """Return (new_text, changes).  Only U+102B/U+102C code units are touched."""
    chars = list(text)
    changes = []
    for off, label, old, new, status, note in scan(text, include_provisional, include_inferred):
        if new is not None:
            chars[off] = new
            changes.append((off, label, old, new, status))
    return "".join(chars), changes


def unmatched_aa(text):
    """Count aa characters outside any recognised cluster (not touched)."""
    seen = {m.start("aa") for m in CLUSTER.finditer(text)}
    return sum(1 for i, c in enumerate(text) if c in (TALL, SHORT) and i not in seen)


def para_ref(text, off):
    """Line number of the offset (the files have one paragraph per line, CRLF)."""
    return "L%d" % (text.count("\n", 0, off) + 1)


def tally(paths, include_provisional=False, examples=3, include_inferred=False):
    stats = defaultdict(lambda: {"tall": 0, "short": 0, "change": 0, "status": None, "ex": []})
    unm = 0
    for p in paths:
        text, _, _ = read_text(p)
        unm += unmatched_aa(text)
        for off, label, old, new, status, note in scan(text, include_provisional, include_inferred):
            s = stats[label]
            s["tall" if old == TALL else "short"] += 1
            s["status"] = status
            if new is not None:
                s["change"] += 1
                if len(s["ex"]) < examples:
                    a, b = max(0, off - 6), off + 3
                    s["ex"].append(f"{p.name}#{para_ref(text, off)} {text[a:off]}[{old}→{new}]{text[off + 1:b]}")
    return stats, unm
