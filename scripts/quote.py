"""Price, time and payments from a list of work, and changes to a quote that was accepted."""
import datetime as dt, html, json, math, re
from decimal import Decimal
import promises
from brief import hidden
from common import Found, block, dates, day, die, hours, money, nice, number, plain, platform, rounded, short_id, span, texts, whole

GROUPS = {"design": "Design", "build": "Building", "test": "Testing", "handover": "Publishing and handover", "talk": "Meetings and planning"}
KEYS = set("title client platform currency rate hours_per_week price fixed_price start deadline budget problem work safety milestones extras not_included client_gives revisions support_days check_days valid_days deposit away fee round_to show_hours from later code_after_payment rules".split())


def pair(x, what):
    """12 or [8, 16] hours."""
    if isinstance(x, list):
        if len(x) != 2:
            die(f"{what}: use one number, or two like [8, 16]")
        lo, hi = number(x[0], what), number(x[1], what)
        if lo > hi:
            die(f"{what}: {lo} is more than {hi}")
        return lo, hi
    n = number(x, what)
    return n, n


def tidy(q):
    """Every field has the kind that the rest of the script expects."""
    for k in ("not_included", "client_gives", "later", "rules"):
        q[k] = texts(q.get(k), k)
    for k in ("title", "client", "currency", "problem", "from"):
        if isinstance(q.get(k), (list, dict, bool)):
            die(f"{k} must be a text")
        q[k] = str(q[k]).strip() if q.get(k) is not None else None
    for k in ("revisions", "support_days", "valid_days"):
        if q.get(k) is not None:
            q[k] = whole(q[k], k)
    for k in ("work", "milestones", "extras"):
        if q.get(k) is not None and (not isinstance(q[k], list) or any(not isinstance(x, dict) for x in q[k])):
            die(f"{k} must be a list of entries like {{\"name\": \"...\"}}")
    if any(not e.get("name") for e in q.get("extras") or []):
        die("An entry in extras has no name")
    for e in q.get("extras") or []:
        e["name"], e["per"] = " ".join(texts(e["name"], "extras: name")), " ".join(texts(e.get("per"), "extras: per"))
        if e.get("paid_by") not in (None, "", "client", "me"):
            die(f"paid_by of \"{e['name']}\" must be \"client\" or \"me\"")
    return q


def rows(q, key="work"):
    out = []
    for i, w in enumerate(q.get(key) or [], 1):
        if not isinstance(w, dict) or not w.get("name"):
            die(f"{key} line {i} has no name")
        if not isinstance(w.get("group", "build"), str) or w.get("group", "build") not in GROUPS:
            die(f"\"{w['name']}\": group must be one of {', '.join(GROUPS)}")
        lo, hi = pair(w.get("hours"), f"Hours of \"{w['name']}\"")
        out.append(dict(w, group=w.get("group", "build"), lo=lo, hi=hi, name=str(w["name"]), text=" ".join(texts(w.get("text"), "text")), milestone=whole(w["milestone"], f"milestone of \"{w['name']}\"", 50) if w.get("milestone") else 1, optional=bool(w.get("optional"))))
    return out


def missing(q):
    """What only the user can know. Nothing of this is ever invented."""
    out = [k for k in ("title", "currency", "rate", "hours_per_week") if q.get(k) in (None, "")]
    if not q.get("work"):
        return out + ["work"]
    if not isinstance(q["work"], list):
        die("work must be a list")
    out += [f"hours of \"{w.get('name')}\"" for w in q.get("work") or [] if isinstance(w, dict) and w.get("hours") in (None, "", [])]
    return out


def split(total, weights, step):
    """Parts that add up to exactly the total."""
    all_, out, run, before = sum(weights), [], Decimal(0), Decimal(0)
    for i, w in enumerate(weights):
        run += w
        now = total if i == len(weights) - 1 else rounded(total * run / all_, step) if all_ else Decimal(0)
        out.append(now - before)
        before = now
    return out


def compute(q):
    tidy(q)
    cur, rate, week = q["currency"], number(q["rate"], "rate"), number(q["hours_per_week"], "hours_per_week")
    if not rate or not week:
        die("rate and hours_per_week must be more than 0")
    all_rows = rows(q)
    work = [w for w in all_rows if not w["optional"]]
    if not work:
        die("Every line is optional. Then there is nothing to price")
    step = number(q.get("round_to", 1), "round_to") or Decimal(1)
    safe = number(q.get("safety", 0) or 0, "safety") / 100
    lo, hi = sum(w["lo"] for w in work), sum(w["hi"] for w in work)
    slo, shi = lo * safe, hi * safe
    kind = q.get("price", "range")
    if not isinstance(kind, str) or kind not in ("range", "fixed", "hourly"):
        die("price must be range, fixed or hourly")
    low, high = rounded((lo + slo) * rate, step), rounded((hi + shi) * rate, step)
    if kind == "fixed":
        total = (number(q["fixed_price"], "fixed_price"),) * 2 if q.get("fixed_price") is not None else (high, high)
    else:
        total = (low, high)
    names = q.get("milestones") or []
    if len(names) > 50:
        die("More than 50 parts")
    n = max([w["milestone"] for w in work] + [len(names), 1])
    stones = []
    for i in range(1, n + 1):
        m = names[i - 1] if i <= len(names) and isinstance(names[i - 1], dict) else {}
        part = [w for w in work if w["milestone"] == i]
        stones.append({"no": i, "name": " ".join(texts(m.get("name"), "The name of a part")) or f"Part {i}", "done_when": " ".join(texts(m.get("done_when"), "done_when")) or None, "wait": whole(m.get("wait_days") or 0, "wait_days"), "work": part, "lo": sum((w["lo"] for w in part), Decimal(0)) * (1 + safe), "hi": sum((w["hi"] for w in part), Decimal(0)) * (1 + safe)})
    dep = number(q.get("deposit", 0) or 0, "deposit") / 100
    if dep >= 1:
        die("deposit must be less than 100")
    first = tuple(rounded(t * dep, step) for t in total)
    a, b = (split(total[k] - first[k], [s["lo" if k == 0 and kind != "fixed" else "hi"] for s in stones], step) for k in (0, 1))
    for s, x, y in zip(stones, a, b):
        s["pay"] = (x, y)
    r = {"cur": cur, "rate": rate, "week": week, "kind": kind, "work": work, "optional": [w for w in all_rows if w["optional"]], "lo": lo, "hi": hi, "slo": slo, "shi": shi, "low": low, "high": high, "total": total, "deposit": first,
         "stones": stones, "extras": [dict(e, amount=number(e.get("cost"), f"Cost of \"{e.get('name')}\"")) for e in q.get("extras") or []], "step": step, "safe": safe}
    calendar(q, r)
    fee = q.get("fee")
    p = platform(q.get("platform"))
    r["platform"] = p
    r["fee"] = sorted(pair(fee, "fee")) if fee is not None else [Decimal(x) for x in p["fee"]] if p and p["fee"] else None
    return r


def calendar(q, r):
    """Ready between the two dates: work by hours per week, then some days in which the client looks at it."""
    check = whole(q["check_days"] if q.get("check_days") is not None else 5, "check_days")
    away = q.get("away") or []
    if not isinstance(away, list) or any(not isinstance(x, list) or len(x) != 2 for x in away):
        die("away must look like [[\"2027-03-10\", \"2027-03-14\"]]")
    away = [(day(a, "away"), day(b, "away")) for a, b in away]
    if any((b - a).days > 366 for a, b in away):
        die("away: more than a year")
    begin = day(q["start"], "start") if q.get("start") else None
    a = b = Decimal(0)
    stand = 0
    for s in r["stones"]:
        a, b = a + s["lo"], b + s["hi"]
        stand += s["wait"]
        wait = check * (s["no"] - 1) + stand
        s["days"] = tuple(math.ceil(x / r["week"] * 7) + wait for x in (a, b))
        if s["days"][1] > 3650:
            die(f"\"{s['name']}\" would take more than ten years. Look at the hours and at hours_per_week")
        if begin:
            s["ready"] = tuple(end(begin, d, away) for d in s["days"])
    r["start"], r["check"] = begin, check


def end(begin, days, away):
    d, left = begin, max(days - 1, 0)
    while any(a <= d <= b for a, b in away):
        d += dt.timedelta(1)
    while left:
        d += dt.timedelta(1)
        if not any(a <= d <= b for a, b in away):
            left -= 1
    return d


# ------------------------------------------------------------------ is it a safe quote?
def check(q, r, brief=None):
    f, cur = Found(), r["cur"]
    unknown = [k for k in q if k not in KEYS and not k.startswith("_")]
    if unknown:
        f.add("FIX SOON", "Q-01", f"The file has names that nobody reads: {', '.join(unknown)}.", "Look for a typing mistake.")
    by = {g: sum((w["hi"] for w in r["work"] if w["group"] == g), Decimal(0)) for g in GROUPS}
    if by["build"] and not by["test"]:
        f.add("BLOCK", "Q-02", f"There is no time for testing. {hours(by['build'])} hours of building are in the quote, and the testing would be unpaid.",
              f"Add a line with the group \"test\". As a rough start take a quarter of the building time: {hours(math.ceil(by['build'] / 4))} hours.")
    if by["build"] and not by["handover"]:
        f.add("FIX SOON", "Q-03", "There is no time for publishing and handover.", "Add a line, or write under \"not_included\" that the client does it.")
    big = [w for w in r["work"] if w["hi"] > 24]
    if big:
        f.add("FIX SOON", "Q-04", "These lines are longer than three days, so work can hide in them: " + ", ".join(f"{w['name']} ({hours(w['hi'])} h)" for w in big[:5]) + ".", "Split them into parts that you can see and test.")
    if len(r["work"]) > 2 and all(w["lo"] == w["hi"] for w in r["work"]) and not r["safe"]:
        f.add("FIX SOON", "Q-05", "All hours are single numbers, and there is no safety for surprises.", "Give each unsure line two numbers, like [8, 16], or set \"safety\" to 10 to 20 percent.")
    wide = [w for w in r["work"] if w["lo"] and w["hi"] > 2 * w["lo"] and w["hi"] - w["lo"] > 3]
    if wide:
        f.add("FIX SOON" if r["kind"] == "fixed" else "GOOD TO KNOW", "Q-06", "Very unsure: " + ", ".join(f"{w['name']} ({hours(w['lo'])} to {hours(w['hi'])} h)" for w in wide[:5]) + ".",
              "Ask one more question, or sell a small paid first step that makes it clear.")
    if r["kind"] == "fixed":
        got = r["total"][1]
        mid = (r["low"] + r["high"]) / 2
        if got < mid:
            f.add("BLOCK" if got < r["low"] else "FIX SOON", "Q-07", f"The fixed price {money(got, cur)} is lower than the {'lowest' if got < r['low'] else 'middle'} of your own estimate ({money(r['low'], cur)} to {plain(r['high'])}). "
                  f"If it takes the full time, you earn {money(rounded(got / (r['hi'] + r['shi']), Decimal('0.01')), cur)} per hour.", "Take work out, or raise the price. A lower price for the same work teaches the client that the first price was wrong.")
    named = q.get("milestones") or []
    late = [s for s in r["stones"] if not s["done_when"]]
    if late:
        f.add("FIX SOON", "Q-08", "Nobody can tell when this part is finished: " + ", ".join(s["name"] for s in late) + ".", "Fill \"done_when\" with something that both can check, for example: \"A new user can book a visit and sees it in the list.\"")
    empty = [s for s in r["stones"] if not s["work"]]
    if empty:
        f.add("FIX SOON", "Q-09", "No work belongs to: " + ", ".join(s["name"] for s in empty) + ".", "Set \"milestone\" in the lines, or remove the part.")
    top = max((s["pay"][1] for s in r["stones"]), default=0)
    if len(r["stones"]) == 1 and not r["deposit"][1] and r["hi"] > 20 and r["kind"] != "hourly":
        f.add("FIX SOON", "Q-10", "All the money comes at the end.", "Make parts with a payment each" + ("." if r["platform"] and r["platform"]["key"] in ("upwork", "fiverr") else ", or ask for a deposit, for example \"deposit\": 30."))
    elif len(named) > 1 and r["total"][1] and top > r["total"][1] * Decimal("0.6"):
        f.add("GOOD TO KNOW", "Q-10", f"One payment is more than 60% of the price ({money(top, cur)}).", "Split this part.")
    if not q.get("not_included"):
        f.add("FIX SOON", "Q-11", "\"not_included\" is empty.", "Write what the client may expect but does not get, for example: texts, pictures, store fees, server costs, tablets, iOS.")
    if not q.get("client_gives"):
        f.add("FIX SOON", "Q-12", "\"client_gives\" is empty.", "Write what you need from the client and by when: access, texts, pictures, answers. Without it their delay is your delay.")
    if q.get("revisions") is None:
        f.add("FIX SOON", "Q-13", "There is no limit for rounds of changes.", "Set \"revisions\", for example 2.")
    for e in r["extras"]:
        if not e.get("paid_by"):
            f.add("FIX SOON", "Q-14", f"Who pays {e.get('name')} ({money(e['amount'], cur)})?", "Set \"paid_by\" to \"client\" or \"me\".")
    if r["start"] and q.get("deadline"):
        limit, last = day(q["deadline"], "deadline"), r["stones"][-1]["ready"]
        if last[1] > limit:
            need = (r["hi"] + r["shi"]) / Decimal(max((limit - r["start"]).days + 1 - r["check"] * (len(r["stones"]) - 1) - sum(s["wait"] for s in r["stones"]), 1)) * 7
            f.add("BLOCK" if last[0] > limit else "FIX SOON", "Q-15", f"The client needs it by {nice(limit)}. With {hours(r['week'])} hours per week it is ready at some day from {dates(*last)}.",
                  f"Take work out of the first version, or say the later date now. To be safe in time you would need {hours(math.ceil(need))} hours per week.")
    if any(w["group"] == "handover" and re.search(r"store|publish|google play", w["name"], re.I) for w in r["work"]) and not any(s["wait"] for s in r["stones"]):
        f.add("GOOD TO KNOW", "Q-20", "The dates have no time for the store. A review takes days, and a new personal Google account first needs a closed test with 12 people for 14 days.", "Set \"wait_days\" in that part.")
    if q.get("budget"):
        b = number(q["budget"], "budget")
        if r["total"][1] > b:
            f.add("FIX SOON", "Q-16", f"The price goes up to {money(r['total'][1], cur)}, and the client spoke of {money(b, cur)}.", f"Say it openly. {money(b, cur)} pays {hours(b / r['rate'])} hours: offer the most useful part for that, and the rest later.")
    texts = [str(q.get("problem") or ""), *map(str, q.get("not_included") or []), *(str(w.get("name")) + ". " + str(w.get("note") or "") for w in r["work"]), *(str(s["done_when"] or "") for s in r["stones"])]
    for name, seen, why, better, _ in promises.promises("\n".join(texts)):
        f.add("FIX SOON", "Q-17", f"\"{seen}\": {why}", better)
    if brief:
        have = " ".join(texts + [str(w.get("name")) for w in r["optional"]] + list(map(str, q.get("client_gives") or [])) + [str(e.get("name")) for e in r["extras"]] + [str(x) for x in q.get("later") or []])
        gone = [h for h in hidden(brief) if not re.search(h["find"], have, re.I)]
        if gone:
            f.add("FIX SOON", "Q-18", "The brief speaks about this, the quote does not: " + ", ".join(f"{h['name']} (\"{h['seen']}\")" for h in gone) + ".", "Put each one into the work, or under \"not_included\".")
    if q.get("support_days") is None:
        f.add("GOOD TO KNOW", "Q-19", "The quote does not say how long you repair mistakes after delivery.", "Set \"support_days\", for example 30.")
    return f


# ------------------------------------------------------------------ show
def option(r, w):
    lo = w["hi"] if r["kind"] == "fixed" else w["lo"]
    return span(rounded(lo * r["rate"], r["step"]), rounded(w["hi"] * r["rate"], r["step"]), lambda x: money(x, r["cur"]))


def show(q, r):
    cur, h = r["cur"], lambda a, b: span(a, b, lambda x: hours(x))
    print(f"\n{q['title']}\n")
    width = max([len(w["name"]) for w in r["work"]] + [24])
    for g, name in GROUPS.items():
        part = [w for w in r["work"] if w["group"] == g]
        if part:
            print(f"  {name}")
            for w in part:
                print(f"    {w['name']:<{width}}  {h(w['lo'], w['hi']):>10} h   {span(w['lo'] * r['rate'], w['hi'] * r['rate'], lambda x: money(x, cur))}")
    if r["safe"]:
        print(f"  {'Safety for surprises, ' + plain(r['safe'] * 100) + '%':<{width + 2}}  {h(r['slo'], r['shi']):>10} h")
    print(f"  {'Total':<{width + 2}}  {h(r['lo'] + r['slo'], r['hi'] + r['shi']):>10} h   at {money(r['rate'], cur)} per hour: {span(r['low'], r['high'], lambda x: money(x, cur))}")
    print()
    what = {"range": "Price", "fixed": "Fixed price", "hourly": "Paid by the hour, estimated"}[r["kind"]]
    block(f"{what}: {span(*r['total'], lambda x: money(x, cur))}", "  ")
    if r["fee"] and r["fee"][1]:
        a, b = r["fee"]
        net = [t * (100 - x) / 100 for t, x in ((r["total"][0], b), (r["total"][1], a))]
        block(f"You receive about {span(rounded(net[0]), rounded(net[1]), lambda x: money(x, cur))} after the {span(a, b, plain)}% fee of {r['platform']['name'] if r['platform'] else 'the platform'}, before tax and bank costs.", "  ")
    elif r["platform"] and r["fee"] is None:
        block(f"The fee of {r['platform']['name']} is not in the list, because it is different for each account. Look it up and set \"fee\".", "  ")
    mine = [e for e in r["extras"] if e.get("paid_by") == "me"]
    if mine:
        block(f"You pay from this: {', '.join(e['name'] + ' ' + money(e['amount'], cur) for e in mine)}.", "  ")
    other = [e for e in r["extras"] if e.get("paid_by") != "me"]
    if other:
        block(f"On top, paid by the client: {', '.join(e['name'] + ' ' + money(e['amount'], cur) + (' per ' + e['per'] if e.get('per') else '') for e in other)}.", "  ")
    print("\n  Payments")
    if r["deposit"][1]:
        print(f"    Before the start: {span(*r['deposit'], lambda x: money(x, cur))}")
    for s in r["stones"]:
        when = f", ready {dates(*s['ready'])}" if r["start"] else f", ready after {span(s['days'][0], s['days'][1], str)} days"
        block(f"{s['no']}. {s['name']}: {span(*s['pay'], lambda x: money(x, cur))}{when}", "    ", "       ")
    if len(r["stones"]) > 1 and r["check"]:
        print(f"    With {hours(r['week'])} hours per week, and {r['check']} days for the client to test each part{', and ' + str(sum(s['wait'] for s in r['stones'])) + ' days of waiting' if any(s['wait'] for s in r['stones']) else ''}.")
    if r["optional"]:
        print("\n  Optional, not in the price")
        for w in r["optional"]:
            print(f"    {w['name']}: {option(r, w)}")


# ------------------------------------------------------------------ the page for the client
def document(q, r):
    """[(kind, value)] - one content for the Markdown and the HTML page. No hourly rate, unless show_hours is true."""
    m = lambda x: money(x, r["cur"])
    out = [("h1", q["title"])]
    out.append(("p", " · ".join(x for x in ["Quote" + (f" for {q['client']}" if q.get("client") else ""), f"from {q['from']}" if q.get("from") else "", nice(dt.date.today()), f"valid for {q['valid_days']} days" if q.get("valid_days") else ""] if x)))
    if q.get("problem"):
        out += [("h2", "What you need"), ("p", q["problem"])]
    out.append(("h2", "What you get"))
    show_h = bool(q.get("show_hours")) or r["kind"] == "hourly"
    for s in r["stones"]:
        out.append(("h3", f"{s['no']}. {s['name']}"))
        out.append(("list", [w["name"] + (f": {w['text']}" if w.get("text") else "") + (f" ({span(w['lo'], w['hi'], hours)} hours)" if show_h else "") for w in s["work"]]))
        if s["done_when"]:
            out.append(("p", f"Finished when: {s['done_when']}"))
    if q.get("not_included"):
        out += [("h2", "Not included"), ("list", list(map(str, q["not_included"])))]
    if r["optional"]:
        out += [("h2", "Optional"), ("list", [f"{w['name']}: {option(r, w)}" for w in r["optional"]])]
    out.append(("h2", "Price and payments"))
    table = [["Part", "Payment", "Ready"]]
    if r["deposit"][1]:
        table.append(["Before the start", span(*r["deposit"], m), ""])
    for s in r["stones"]:
        table.append([f"{s['no']}. {s['name']}", span(*s["pay"], m), dates(*s['ready']) if r["start"] else f"after {span(s['days'][0], s['days'][1], str)} days"])
    table.append(["Total", span(*r["total"], m), ""])
    out.append(("table", table))
    if r["kind"] == "range":
        out.append(("p", "The range shows what is still unsure. You pay the real work inside this range, and never more than the higher number without your yes."))
    if r["kind"] == "hourly":
        out.append(("p", f"You pay the real hours, {m(r['rate'])} each. The range is an estimate. I tell you before it goes over the higher number."))
    ex = [e for e in r["extras"] if e.get("paid_by") != "me"]
    if ex:
        out.append(("p", "Costs of other companies, paid by you directly: " + ", ".join(f"{e['name']} {m(e['amount'])}" + (f" per {e['per']}" if e.get("per") else "") for e in ex) + "."))
    if q.get("client_gives"):
        out += [("h2", "What I need from you"), ("list", list(map(str, q["client_gives"]))), ("p", "If something comes later, the dates move by the same number of days.")]
    rules = []
    if q.get("revisions") is not None:
        n = int(q["revisions"])
        rules.append(f"Each part includes {n} {'round' if n == 1 else 'rounds'} of changes to what is written above.")
    rules.append("New wishes are welcome. You get the price and the new date first, and I begin after your yes.")
    if r["check"]:
        rules.append(f"You have {r['check']} days to test each part. If something does not work as written, I repair it.")
    if q.get("support_days"):
        rules.append(f"For {int(q['support_days'])} days after the last delivery I repair mistakes in the delivered work without extra cost. New functions, and changes made by phones, stores or other companies, are not part of this.")
    if q.get("code_after_payment"):
        rules.append("The accounts for store, server and payment are in your name. After the payment of a part, its code is yours.")
    rules += map(str, q.get("rules") or [])
    out += [("h2", "How we work"), ("list", rules)]
    return out


def markdown(doc):
    t = []
    for k, v in doc:
        if k[0] == "h":
            t.append("#" * int(k[1]) + " " + v)
        elif k == "p":
            t.append(v)
        elif k == "list":
            t.append("\n".join("- " + x for x in v))
        else:
            t.append("\n".join("| " + " | ".join(c.replace("|", "/") for c in row) + " |" + ("\n|---|---|---|" if i == 0 else "") for i, row in enumerate(v)))
    return "\n\n".join(t) + "\n"


CSS = """*{box-sizing:border-box}body{font:11pt/1.5 -apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;color:#1c2430;background:#eef1f4;margin:0}
main{background:#fff;max-width:210mm;margin:24px auto;padding:20mm 18mm}h1{font-size:22pt;line-height:1.2;margin:0 0 4px}h1+p{color:#5a6676;margin:0 0 20px;padding-bottom:14px;border-bottom:3px solid #1f6f5c}
h2{font-size:13pt;color:#1f6f5c;margin:22px 0 6px}h3{font-size:11.5pt;margin:14px 0 2px}p{margin:6px 0}ul{margin:4px 0 8px;padding-left:20px}li{margin:2px 0}
table{border-collapse:collapse;width:100%;margin:8px 0}th,td{text-align:left;padding:7px 8px;border-bottom:1px solid #d9dfe5;vertical-align:top}th{color:#5a6676;font-weight:600}tr:last-child td{font-weight:700;border-bottom:0;border-top:2px solid #1c2430}
@media(max-width:700px){main{margin:0;padding:20px}}@page{size:A4;margin:16mm}@media print{body{background:#fff}main{margin:0;padding:0;max-width:none}h2,h3{break-after:avoid}table,li{break-inside:avoid}}"""


def page(doc):
    e = html.escape
    t = []
    for k, v in doc:
        if k == "list":
            t.append("<ul>" + "".join(f"<li>{e(x)}</li>" for x in v) + "</ul>")
        elif k == "table":
            t.append("<table>" + "".join("<tr>" + "".join(f"<{'th' if i == 0 else 'td'}>{e(c)}</{'th' if i == 0 else 'td'}>" for c in row) + "</tr>" for i, row in enumerate(v)) + "</table>")
        else:
            t.append(f"<{k}>{e(v)}</{k}>")
    return f"<!DOCTYPE html>\n<html lang=\"en\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"><title>{e(doc[0][1])}</title><style>{CSS}</style></head>\n<body><main>\n" + "\n".join(t) + "\n</main></body></html>\n"


# ------------------------------------------------------------------ accepted quotes and changes
def print_of(q):
    """The same content gives the same print, whatever the order in the file."""
    return short_id(json.dumps({k: v for k, v in q.items() if not k.startswith("_")}, sort_keys=True, ensure_ascii=False))


def change(base, c):
    """The difference only. The accepted quote stays as it is."""
    q = base["quote"]
    r = compute(q)
    if not c.get("title"):
        die("The change needs a title")
    c = tidy(dict(c))
    gone = []
    for n in texts(c.get("remove"), "remove"):
        w = next((w for w in r["work"] if w["name"].lower() == str(n).lower()), None)
        if not w:
            die(f"\"{n}\" is not in the accepted quote. Lines: {', '.join(w['name'] for w in r['work'])}")
        gone.append(w)
    new = rows(c)
    if not new and not gone and not c.get("extras"):
        die("The change has no work, nothing to remove and no extras")
    s = 1 + r["safe"]
    add, sub = [sum((w[k] for w in new), Decimal(0)) * s for k in ("lo", "hi")], [sum((w[k] for w in gone), Decimal(0)) * s for k in ("lo", "hi")]
    if q.get("price") == "fixed":
        add[0], sub[0] = add[1], sub[1]
    delta = [a - b for a, b in zip(add, sub)]
    delta.sort()
    pay = [rounded(x * r["rate"], r["step"]) for x in delta]
    extra = sum((number(e.get("cost"), f"Cost of \"{e.get('name')}\"") for e in c.get("extras") or [] if e.get("paid_by") == "me"), Decimal(0))
    pay = [x + extra for x in pay]
    return {"r": r, "new": new, "gone": gone, "hours": delta, "pay": pay, "days": [math.ceil(x / r["week"] * 7) for x in delta], "extras": c.get("extras") or []}


def signed(lo, hi, show, zero="no change"):
    """+USD 743 to 1,018, or -USD 200, or from -USD 50 to +USD 75."""
    if lo == hi == 0:
        return zero
    f = lambda x: ("+" if x > 0 else "-" if x < 0 else "") + show(abs(x))
    if lo == hi:
        return f(lo)
    if lo >= 0:
        return "+" + span(lo, hi, show)
    return "-" + span(-hi, -lo, show) if hi <= 0 else f"from {f(lo)} to {f(hi)}"
