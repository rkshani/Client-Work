"""Read a job post or the message of a client: warning signs, what is missing, and work that nobody has named."""
import json, re
from decimal import Decimal
from common import HERE, Found, block, hours, money, plain, said_no

FLAGS = json.loads((HERE / "flags.json").read_text("utf-8"))
HIDDEN = json.loads((HERE / "hidden.json").read_text("utf-8"))

CUR = {"$": "USD", "us$": "USD", "usd": "USD", "dollar": "USD", "dollars": "USD", "€": "EUR", "eur": "EUR", "euro": "EUR", "euros": "EUR", "£": "GBP", "gbp": "GBP", "aud": "AUD", "a$": "AUD", "au$": "AUD",
       "cad": "CAD", "c$": "CAD", "ca$": "CAD", "₹": "INR", "inr": "INR", "rs": "PKR", "rs.": "PKR", "pkr": "PKR", "aed": "AED", "sar": "SAR", "bhd": "BHD", "chf": "CHF", "nzd": "NZD", "sgd": "SGD", "qar": "QAR", "kwd": "KWD"}
SIGN = r"(?:us\$|au\$|ca\$|[ac]\$|\$|€|£|₹|\b(?:usd|eur|gbp|aud|cad|inr|pkr|rs\.?|aed|sar|bhd|chf|nzd|sgd|qar|kwd)\b)"
WORD = r"\b(?:usd|eur|euros?|gbp|aud|cad|inr|pkr|rs|aed|sar|bhd|chf|nzd|sgd|qar|kwd|dollars?)\b"
NUM = r"\d{1,3}(?:,\d{3})+(?:\.\d{1,2})?|\d+(?:\.\d{1,2})?"
MONEY = re.compile(rf"(?P<c1>{SIGN})\s?(?P<a>{NUM})(?P<k1>k\b)?(?:\s?(?:-|–|—|to)\s?(?:{SIGN})?\s?(?P<b>{NUM})(?P<k2>k\b)?)?|(?<![\w.,])(?P<a2>{NUM})(?P<k3>k)?(?:\s?(?:-|–|—|to)\s?(?P<b2>{NUM})(?P<k4>k)?)?\s?(?P<c2>{WORD}|\$|€|£)", re.I)
HOURLY = re.compile(r"^\s?(?:usd|eur|gbp)?\s?(?:/|per|an|a|each)\s?(?:hour|hr|h)\b", re.I)
KNOW = [
    ("budget", "the budget", r"\bbudget\b|\bprice range\b|\bfixed.?price\b|\bhourly\b", "Is there a budget, or a range, that I should plan for?"),
    ("deadline", "the date", r"\b(deadline|due|timeline|(by|before|until|end of|in|on) (the end|the \d|\d+|january|february|march|april|may|june|july|august|september|october|november|december|monday|friday|next)|within \d|(\d+|an?|one|two|three|four|six|few) ?(-|to)? ?\d* ?(days?|weeks?|months?)|asap|urgent\w*|launch(es|ing)? (in|on|by))\b", "Is there a day on which it must be ready, and what happens on that day?"),
    ("users", "who will use it", r"\b(users?|customers?|clients?|students?|patients?|drivers?|staff|employees|team|visitors|buyers|members|parents|teachers|riders|guests|tenants)\b", "Who will use it, and what do they do today without it?"),
    ("goal", "why they want it", r"\b(because|so that|in order to|goal|problem|currently|at the moment|right now|we (want|need) to (\w+ ){0,3}(save|reduce|grow|sell|replace|stop|increase|improve)|instead of|purpose|struggl\w+)\b", "What gets better for your business when this is ready?"),
    ("first", "what must come first", r"\b(mvp|first version|v1|phase|must.?have|nice.?to.?have|priorit\w+|optional|later version)\b", "Which three things must the first version have, and what can wait?"),
]


def amounts(text):
    """[(currency, low, high, per hour?, position, words)]"""
    out = []
    for m in MONEY.finditer(text):
        a, b = m.group("a") or m.group("a2"), m.group("b") or m.group("b2")
        c = (m.group("c1") or m.group("c2")).lower().strip()
        ka, kb = m.group("k1") or m.group("k3"), m.group("k2") or m.group("k4")
        lo, hi = Decimal(a.replace(",", "")), Decimal((b or a).replace(",", ""))
        lo = lo * 1000 if ka or (kb and b and lo < hi) else lo  # 5-10k is 5,000 to 10,000, but 500-1k is 500 to 1,000
        hi = hi * 1000 if kb or (ka and not b) else hi
        hi = max(lo, hi)
        out.append((CUR.get(c, CUR.get(c.rstrip("."), c.upper())), lo, hi, bool(HOURLY.match(text[m.end():])), m.start(), m.group(0).strip()))
    return out


def about_users(text, a, b):
    """'Users pay a registration fee in the app' is a function of the app, not a wish to you."""
    left = max(text.rfind(c, 0, a) for c in ".!?\n;") + 1
    end = min([i for i in (text.find(c, b) for c in ".!?\n;") if i >= 0] or [len(text)])
    return re.search(r"\b(users?|customers?|students?|buyers?|players?|members?|visitors?|guests?|drivers?|patients?|teachers?|parents?|passengers?|shoppers?|tenants?|the (app|shop|store|salon|system|admin|booking|order)|app offers)\b", text[left:a], re.I) \
        and not re.search(r"\b(you|your|freelancers?|developers?|candidates?|applicants?|contractors?)\b", text[left:end], re.I)


def flags(text, on=None):
    out = []
    for f in FLAGS:
        if "on" in f and on not in f["on"]:
            continue
        for m in re.finditer(f["words"], text, re.I):
            if not said_no(text, m.start()) and not (f.get("to_you") and about_users(text, m.start(), m.end())):
                out.append(dict(f, seen=" ".join(m.group(0).split())))
                break
    return out


REPAIR = {"bug", "oldcode", "payments", "ios", "store", "push", "api", "backend", "login"}


def is_repair(text):
    """A job to repair something needs other questions than a new app."""
    new = re.search(r"\b(build|create|develop|make|need|want|looking for) (\w+ ){0,3}(new |mobile |android |simple |web )?(app|website|platform|mvp|system)\b", text, re.I)
    return bool(re.search(r"\b(fix(ing)?|repair|solve|bugs?|crash\w*|broken|not working)\b", text, re.I)) and not new


def hidden(text):
    out, only = [], REPAIR if is_repair(text) else None
    for h in HIDDEN:
        if only and h["key"] not in only:
            continue
        for m in re.finditer(h["words"], text, re.I):
            if not said_no(text, m.start()):
                out.append(dict(h, seen=m.group(0)))
                break
    return out


def orders(text):
    """Small tests in a post, such as: begin your answer with the word "blue"."""
    q = r"[\"'“”‘’«»*]+"
    first = re.search(rf"\b(?:start|begin)\w*\b[^.\n]{{0,60}}?\b(?:with|by (?:writing|typing|saying))\b[^.\n\"'“”‘’«»*]{{0,30}}{q}([^\"“”«»*\n]{{1,60}}?){q}(?!\w)", text, re.I)
    if first:  # 'start with the "Home" screen' is about the app
        row = re.split(r"[.!?\n]", text[:first.start()])[-1] + first.group(0)
        first = first if re.search(r"\b(proposals?|repl(y|ies)|answers?|applications?|cover|letter|messages?|responses?|bids?|offers?|word|e-?mail)\b", row, re.I) else None
    any_ = re.search(rf"\b(?:include|mention|write|type|add|put|use)\b[^.\n\"“”«»*]{{0,30}}\b(?:word|phrase|code|keyword|sentence|text|number)\b[^.\n\"'“”‘’«»*]{{0,30}}{q}([^\"“”«»*\n]{{1,60}}?){q}(?!\w)", text, re.I)
    return (first.group(1).strip(" .,") if first else None), (any_.group(1).strip(" .,") if any_ and not first else None)


def questions(text):
    out = []
    for s in re.split(r"(?<=[.!?])\s+|\n+", text):
        s = s.strip(" -*•\t0123456789.)")
        if s.endswith("?") and len(s.split()) > 2:
            out.append(s)
    return out


def look(text, on=None, me=None):
    me = me or {}
    f = Found()
    for x in flags(text, on):
        f.add(x["level"], "", f"{x['name']} (\"{x['seen']}\"). {x['why']}", x["do"])
    paid = [a for a in amounts(text)]
    near = [a for a in paid if re.search(r"budget|pay|price|offer|rate|fixed|cost", text[max(0, a[4] - 60):a[4] + 60], re.I)] or paid
    return {"found": f, "hidden": hidden(text), "missing": [k for k in KNOW if not (k[0] in ("goal", "first", "users") and is_repair(text)) and not re.search(k[2], text, re.I) and not (k[0] == "budget" and near)], "money": near[:3], "first": orders(text)[0], "word": orders(text)[1],
            "asks": questions(text), "words": len(text.split()), "title": next((x.strip() for x in text.strip().split("\n") if x.strip()), "")}


def show(r, me, cur=None):
    print(f"\nThe brief has {r['words']} words.")
    if r["found"].list:
        print("\nWarning signs")
        r["found"].show()
    else:
        block("No known warning sign. This is only a list of usual words: read the post yourself, and look at the reviews and the payments of the client.", "\n", "")
    if r["first"]:
        block(f'The client tests if you read the post: begin your answer with "{r["first"]}".', "\n", "")
    if r["word"]:
        block(f'The client tests if you read the post: "{r["word"]}" must be in your answer.', "\n", "")
    if r["asks"]:
        print("\nQuestions of the client. Your answer must cover each one:")
        for q in r["asks"][:10]:
            block(q, "  - ", "    ")
    if r["money"]:
        print("\nMoney in the brief")
        rate = me.get("rate")
        for c, lo, hi, per, _, seen in r["money"]:
            t = f"{money(lo, c)}" + (f" to {plain(hi)}" if hi != lo else "") + (" per hour" if per else "")
            if rate and not per and c == me.get("currency"):
                t += f": at your rate of {money(rate, c)} this pays {hours(lo / Decimal(str(rate)))}" + (f" to {hours(hi / Decimal(str(rate)))}" if hi != lo else "") + " hours, before fees"
            block(t, "  - ", "    ")
    if r["hidden"]:
        print("\nWork behind the words. Put each point in the quote, or under \"not included\":")
        for h in r["hidden"]:
            block(f"{h['name']} (\"{h['seen']}\"): {'; '.join(h['work'])}", "  - ", "    ")
    ask = [h["ask"] for h in r["hidden"]]
    miss = [(k[1], k[3]) for k in r["missing"]]
    if miss:
        print("\nThe brief does not say: " + ", ".join(m[0] for m in miss) + ".")
    if ask or miss:
        print("\nQuestions you can ask. Take the two or three that change the price most:")
        for q in ([m[1] for m in miss] + ask)[:9]:
            block(q, "  - ", "    ")


def skeleton(r, title, me, on):
    """A quote file to fill in. Hours stay empty: the script does not guess them."""
    lines = [{"name": "Design" if h["key"] == "design" else h["name"], "group": "design" if h["key"] == "design" else "handover" if h["key"] == "store" else "build", "hours": None, "milestone": None, "note": "; ".join(h["work"])}
             for h in r["hidden"]]
    lines += [{"name": "Testing on real devices", "group": "test", "hours": None, "milestone": None}]
    if not any(x["group"] == "handover" for x in lines):
        lines.append({"name": "Handover", "group": "handover", "hours": None, "milestone": None})
    money_ = next((a for a in r["money"] if not a[3]), None)
    return {"title": title, "client": None, "platform": on or (me.get("platforms") or [None])[0], "currency": me.get("currency"), "rate": me.get("rate"), "hours_per_week": me.get("hours_per_week"), "price": "range",
            "start": None, "deadline": None, "budget": str(money_[2]) if money_ else None, "problem": None, "work": lines, "safety": 15,
            "milestones": [{"name": None, "done_when": None, "wait_days": 0}], "extras": [], "not_included": [], "client_gives": [], "revisions": 2, "support_days": 30, "check_days": 5, "code_after_payment": True, "valid_days": 14}
