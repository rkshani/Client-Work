"""Small helpers for all commands: files, money, dates, and findings."""
import datetime as dt, hashlib, json, re, textwrap
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path

HERE = Path(__file__).resolve().parent
RULES = json.loads((HERE / "rules.json").read_text("utf-8"))
LEVEL = ["BLOCK", "FIX SOON", "GOOD TO KNOW"]


class Stop(Exception):
    """The command cannot go on. The text says what is missing."""


def die(text):
    raise Stop(text)


# ------------------------------------------------------------------ files
def read_text(name):
    p = Path(name)
    if not p.is_file():
        die(f"{name} was not found")
    raw = p.read_bytes()
    if raw[:4] in (b"PK\x03\x04", b"%PDF"):
        die(f"{p.name} is no text file. Copy the text into a .txt file first")
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16", "replace")
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("cp1252", "replace")


def read_json(name):
    try:
        data = json.loads(read_text(name))
    except ValueError as e:
        die(f"{name} is not valid JSON: {e}")
    if not isinstance(data, dict):
        die(f"{name} must begin with {{ and end with }}")
    return data


def save(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = data if isinstance(data, str) else json.dumps(data, indent=1, ensure_ascii=False) + "\n"
    path.write_text(text, "utf-8")
    return path


def short_id(*parts):
    return hashlib.sha256("\n".join(map(str, parts)).encode("utf-8")).hexdigest()[:6]


def about_me(start):
    """me.json lies in the folder of the file or in one of the two folders above."""
    p = Path(start).resolve()
    p = p if p.is_dir() else p.parent
    for d in [p, *list(p.parents)[:2]]:
        if (d / "me.json").is_file():
            me = read_json(d / "me.json")
            for k in ("services", "platforms", "niches", "countries", "avoid"):
                me[k] = texts(me.get(k), f"me.json: {k}")
            for k in ("rate", "hours_per_week"):
                me[k] = str(number(me[k], f"me.json: {k}")) if me.get(k) not in (None, "") else None
                if me[k] and not number(me[k], k):
                    die(f"me.json: {k} must be more than 0")
            for k in ("name", "currency"):
                me[k] = " ".join(texts(me.get(k), f"me.json: {k}")) or None
            if me.get("proof") not in (None, "") and not isinstance(me["proof"], (list, str)):
                die("me.json: proof must be a list")
            me["proof"] = [me["proof"]] if isinstance(me.get("proof"), str) else me.get("proof") or []
            return me
    return {}


# ------------------------------------------------------------------ money and dates
def number(x, what):
    """A number from JSON as Decimal. No number is never treated as zero."""
    if isinstance(x, bool) or x is None or isinstance(x, (list, dict)):
        die(f"{what} is missing or is no number")
    try:
        n = Decimal(str(x))
    except InvalidOperation:
        die(f"{what}: '{x}' is no number")
    if not n.is_finite() or n < 0 or n > 10 ** 9:
        die(f"{what}: '{x}' cannot be used")
    return n


def whole(x, what, top=3650):
    n = number(x, what)
    if n != n.to_integral_value() or n > top:
        die(f"{what}: '{x}' must be a whole number up to {top}")
    return int(n)


def texts(x, what):
    """A list of sentences. One sentence without a list is fine too."""
    if x in (None, ""):
        return []
    if isinstance(x, str):
        return [x]
    if not isinstance(x, list) or any(isinstance(i, (list, dict, bool)) or i is None for i in x):
        die(f"{what} must be a list of sentences")
    return [str(i) for i in x]


def rounded(x, step=Decimal(1)):
    return (x / step).quantize(Decimal(1), ROUND_HALF_UP) * step


def plain(x):
    """12.50 stays 12.50, 12.00 becomes 12, 1200 becomes 1,200."""
    x = Decimal(x)
    return f"{x:,.0f}" if x == x.to_integral_value() else f"{x:,.2f}"


def hours(x):
    return f"{Decimal(x).quantize(Decimal('0.1')).normalize():f}"


def money(x, cur):
    return f"{cur} {plain(x)}"


def span(lo, hi, show):
    a, b = show(lo), show(hi)
    return a if a == b else f"{a} to {b.split(' ', 1)[1] if a.split(' ')[0] == b.split(' ')[0] and ' ' in b else b}"


def day(text, what):
    try:
        return dt.date.fromisoformat(str(text))
    except ValueError:
        die(f"{what}: '{text}' is no date like 2027-01-31")


def nice(d):
    return f"{d.day} {d:%B %Y}"


def dates(a, b):
    """17 to 20 January 2027, or 27 January to 2 February 2027."""
    if a == b:
        return nice(b)
    if (a.year, a.month) == (b.year, b.month):
        return f"{a.day} to {nice(b)}"
    return f"{a.day} {a:%B}{'' if a.year == b.year else f' {a.year}'} to {nice(b)}"


# ------------------------------------------------------------------ findings
class Found:
    def __init__(self):
        self.list = []

    def add(self, level, code, text, fix=""):
        self.list.append({"level": level, "code": code, "text": text, "fix": fix})

    def worst(self):
        return min((LEVEL.index(f["level"]) for f in self.list), default=9)

    def show(self):
        for f in sorted(self.list, key=lambda f: LEVEL.index(f["level"])):
            block(f"{f['level']}{' ' + f['code'] if f['code'] else ''}: {f['text']}", "  ", "     ")
            if f["fix"]:
                block("Do: " + f["fix"], "     ", "         ")


def block(text, first="", rest=None, width=92):
    rest = first if rest is None else rest
    print(textwrap.fill(text, width, initial_indent=first, subsequent_indent=rest, break_long_words=False, break_on_hyphens=False))


def platform(name):
    if not name:
        return None
    if isinstance(name, (list, dict)):
        die("platform must be one name")
    key = re.sub(r"\W", "", str(name)).lower()
    if key not in RULES["platforms"]:
        die(f"'{name}' is not known. Known: {', '.join(RULES['platforms'])}. For all others use direct")
    return dict(RULES["platforms"][key], key=key)


def said_no(text, at):
    """'no Telegram please' is not the same as 'write me on Telegram'."""
    before = re.split(r"[.!?\n;]", text[max(0, at - 60):at])[-1]
    return bool(re.search(r"\b(no|not|never|don'?t|do not|won'?t|cannot|can'?t|without|avoid|instead of|nor)\b[^,]{0,35}$", before, re.I))
