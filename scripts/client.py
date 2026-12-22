#!/usr/bin/env python3
"""From a client's message to a fair price, a good proposal and a calm project.

  client.py start FOLDER                              make me.json (who you are) and an empty list for businesses
  client.py brief JOB.txt [--on upwork] [--make q.json]   warning signs, hidden work, questions to ask
  client.py quote QUOTE.json [--brief JOB.txt] [--page]    price, dates, payments; --page writes the page for the client
  client.py check TEXT.txt [--brief JOB.txt] [--quote q.json] [--on upwork]   check a proposal before you send it
  client.py check MAIL.txt --mail --to US             check a cold e-mail, with the rules of that country
  client.py leads LIST.csv                            clean and rank a list of businesses
  client.py accept QUOTE.json                         the client said yes: this version is fixed now
  client.py change QUOTE.json CHANGE.json [--agreed]  what does a new wish cost? The accepted quote stays as it is
  client.py log QUOTE.json --done "..." --hours 5     diary of the project; status QUOTE.json shows it
  client.py message QUOTE.json progress               draft of a message: kickoff, progress, waiting, late, newwish,
                                                      handover, payment, followup, decline
  client.py track [add "Title" --on upwork]           all offers: what was sent, answered and won

It never sends anything and never uses the internet. It writes only next to your files, in .client-work.
"""
import argparse, datetime as dt, sys
from decimal import Decimal
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import brief, leads, proposal, quote, talk
from common import RULES, Stop, about_me, block, day, die, money, nice, number, platform, read_json, read_text, save, span

ME = {"name": None, "services": [], "currency": None, "rate": None, "hours_per_week": None, "platforms": [], "proof": [], "niches": [], "countries": [], "avoid": []}


def today(a):
    return day(a.today, "--today") if a.today else dt.date.today()


def book_of(file):
    p = Path(file)
    b = p.parent / ".client-work" / (p.stem + ".json")
    return b, (read_json(b) if b.exists() else {"accepted": None, "quote": None, "changes": [], "log": []})


def need_brief(name):
    t = read_text(name)
    if len(t.split()) < 5:
        print(f"BLOCKED: {name} has no brief in it. Ask the client what is needed. Nothing was invented.")
        raise SystemExit(2)
    return t


def load_quote(file):
    q = read_json(file)
    me = about_me(file)
    fixed = book_of(file)[1]["quote"] or {}  # after the yes, a new rate in me.json must not change this quote
    for k, mine in (("currency", "currency"), ("rate", "rate"), ("hours_per_week", "hours_per_week"), ("from", "name")):
        if q.get(k) is None:
            q[k] = fixed.get(k) if fixed else me.get(mine)
    lack = quote.missing(q)
    if lack:
        block("BLOCKED: these are missing: " + ", ".join(lack) + ". Only you know them. Nothing was invented.")
        raise SystemExit(2)
    return q, me


def start(a):
    d = Path(a.folder)
    made = []
    if not (d / "me.json").exists():
        made.append(save(d / "me.json", ME))
    if not (d / "businesses.csv").exists():
        made.append(save(d / "businesses.csv", ",".join(leads.TEMPLATE) + "\n"))
    print("Made: " + ", ".join(map(str, made)) if made else "Everything is there already. Nothing was changed.")
    print("Next: fill me.json. Under \"proof\" write only what you can show, for example\n  {\"claim\": \"Booking app for a barber shop, 2025\", \"link\": \"https://...\"}")
    return 0


def do_brief(a):
    t = need_brief(a.file)
    me = about_me(a.file)
    on = platform(a.on)
    r = brief.look(t, on and on["key"], me)
    brief.show(r, me)
    if a.make:
        if Path(a.make).exists():
            die(f"{a.make} is there already. It was not changed")
        title = a.title or (r["title"] if len(r["title"]) < 81 and r["title"][-1:] not in ".!?" else Path(a.make).stem.replace("-", " ").replace("_", " ").capitalize())
        save(a.make, brief.skeleton(r, title, me, on and on["key"]))
        print(f"\nWritten: {a.make}. The hours are empty. Fill them, then: client.py quote {a.make} --brief {a.file}")
    return 2 if r["found"].worst() == 0 else 0


def do_quote(a):
    q, _ = load_quote(a.file)
    r = quote.compute(q)
    quote.show(q, r)
    f = quote.check(q, r, need_brief(a.brief) if a.brief else None)
    _, b = book_of(a.file)
    if b["accepted"] and quote.print_of(q) != quote.print_of(b["quote"]):
        f.add("BLOCK", "Q-00", f"The client said yes to this quote on {nice(day(b['accepted'], 'accepted'))}, and the file is different now.", "Put the file back, and use the change command for new wishes.")
    print("\nCheck")
    f.show() if f.list else print("  Nothing to repair.")
    if not a.brief:
        print("  Not checked: if the quote covers all of the brief (use --brief).")
    if a.page:
        if f.worst() == 0:
            print("\nNo page was written, because of the BLOCK above.")
        else:
            doc = quote.document(q, r)
            base = Path(a.file).with_suffix("")
            print(f"\nFor the client: {save(base.with_suffix('.html'), quote.page(doc))} (open it in the browser and print it as PDF) and {save(base.with_suffix('.md'), quote.markdown(doc))}")
            print("Read it before you send it. Every sentence in it is a promise.")
    return 2 if f.worst() == 0 else 0


def do_check(a):
    t = read_text(a.file)
    if not t.strip():
        die(f"{a.file} is empty")
    on = platform(a.on)
    b = need_brief(a.brief) if a.brief else None
    r = None
    if a.quote:
        q, _ = load_quote(a.quote)
        r = quote.compute(q)
        on = on or r["platform"]
    folder = Path(a.file).resolve().parent
    old = [(p.name, read_text(p)) for p in sorted(folder.glob("*.txt")) if p.resolve() not in (Path(a.file).resolve(), Path(a.brief).resolve() if a.brief else None)] if a.old else []
    kind = "mail" if a.mail else "message" if a.message else "proposal"
    f = proposal.check(t, on, b, r, about_me(a.file), a.to, old, a.limit, kind)
    n = len(t.strip())
    top = a.limit or (on or {}).get("limit")
    print(f"\n{n} characters" + (f" of {top}" if top else "") + f", {len(t.split())} words.")
    f.show() if f.list else print("  Nothing to repair.")
    skipped = [x for x, y in (("the wishes of the client (--brief)", b), ("the numbers (--quote)", r), ("the rules of the platform (--on)", on or a.mail)) if not y]
    if skipped and kind != "message":
        print("\n  Not checked: " + ", ".join(skipped) + ".")
    return 2 if f.worst() == 0 else 0


def do_leads(a):
    me = about_me(a.file)
    if not me.get("services"):
        print("BLOCKED: me.json with your \"services\" is missing next to the list. Without it nobody can say who fits. Nothing was invented. Make it with: client.py start FOLDER")
        return 2
    rows, _, unused = leads.load(a.file)
    out, n = leads.work(rows, me, today(a))
    leads.show(out, n, unused, a.top)
    p = Path(a.out) if a.out else Path(a.file).with_name(Path(a.file).stem + "-short.csv")
    if p.resolve() == Path(a.file).resolve():
        die("--out would write over your list")
    print(f"\nWritten: {save(p, leads.table(out))}")
    return 0


def accept(a):
    q, _ = load_quote(a.file)
    r = quote.compute(q)
    p, b = book_of(a.file)
    if b["accepted"]:
        if quote.print_of(q) == quote.print_of(b["quote"]):
            print(f"Already fixed on {b['accepted']}. Nothing was changed.")
            return 0
        die(f"A different version was fixed on {b['accepted']}. For new wishes use the change command")
    b.update(accepted=today(a).isoformat(), quote=q)
    keep(p, b)
    print(f"Fixed: {span(*r['total'], lambda x: money(x, r['cur']))}, on {b['accepted']}. Keep the written yes of the client too.")
    return 0


def keep(p, b):
    if not (p.parent / ".gitignore").exists():
        save(p.parent / ".gitignore", "*\n")
    save(p, b)


def do_change(a):
    p, b = book_of(a.file)
    if not b["accepted"]:
        die("This quote is not fixed yet. Before the yes, change the quote itself. After it: client.py accept " + a.file)
    c = read_json(a.change)
    lack = quote.missing(dict(c, title="x", currency="x", rate=1, hours_per_week=1)) if c.get("work") else []
    if lack:
        block("BLOCKED: these are missing: " + ", ".join(lack) + ". Nothing was invented.")
        return 2
    d = quote.change(b, c)
    r, m = d["r"], lambda x: money(x, d["r"]["cur"])
    same = next((x for x in b["changes"] if x["print"] == quote.print_of(c)), None)
    done = [x for x in b["changes"] if x is not same]
    old = [t + sum(Decimal(x["pay"][k]) for x in done) for k, t in enumerate(r["total"])]
    print(f"\nChange {same['no'] if same else len(b['changes']) + 1}: {c['title']}")
    for w in d["new"]:
        print(f"  + {w['name']}  {span(w['lo'], w['hi'], quote.hours)} h")
    for w in d["gone"]:
        print(f"  - {w['name']}  {span(w['lo'], w['hi'], quote.hours)} h")
    if r["safe"]:
        print(f"  with {quote.plain(r['safe'] * 100)}% safety, as in the quote")
    print(f"\n  Price: {quote.signed(*d['pay'], m)}")
    print(f"  Time:  {quote.signed(*d['days'], lambda x: str(x) + (' day' if x == 1 else ' days'))}")
    ex = [e for e in d["extras"] if e.get("paid_by") != "me"]
    if ex:
        block("Paid by the client on top: " + ", ".join(f"{e['name']} {m(number(e['cost'], 'cost'))}" for e in ex), "  ")
    print(f"\n  Accepted quote:      {span(*r['total'], m)} (not changed)")
    if done:
        print(f"  With agreed changes: {span(*old, m)}")
    print(f"  New total:           {span(old[0] + d['pay'][0], old[1] + d['pay'][1], m)}")
    if d["new"] and not any(w["group"] == "test" for w in d["new"]):
        block("FIX SOON: The change has no line for testing.", "\n  ", "  ")
    if same:
        print(f"\n  Agreed on {same['date']} already. Nothing was added.")
    elif a.agreed:
        b["changes"].append({"no": len(b["changes"]) + 1, "title": c["title"], "date": today(a).isoformat(), "pay": [str(x) for x in d["pay"]], "hours": [str(x) for x in d["hours"]], "print": quote.print_of(c), "change": c})
        keep(p, b)
        print("\n  Saved as agreed.")
    else:
        block("Not agreed yet. Send the price and the date, and wait for a written yes. Then run it again with --agreed.", "\n  ", "  ")
    return 0


def running(a):
    q, me = load_quote(a.file)
    p, b = book_of(a.file)
    q = b["quote"] or q
    return q, me, quote.compute(q), p, b


def do_log(a):
    _, _, r, p, b = running(a)
    if a.part and not any(s["no"] == a.part for s in r["stones"]):
        die(f"There is no part {a.part}")
    e = talk.entry(b, a, today(a))
    if e:
        keep(p, b)
    print("Written down." if e else "This is in the diary already. Nothing was added.")
    return 0


def do_status(a):
    q, _, r, _, b = running(a)
    talk.status(q, r, b)
    return 0


def do_message(a):
    q, me, r, p, b = running(a)
    t = talk.message(a.kind, q, r, b, today(a), a.part, me)
    print(t)
    hole = [m.group(0) for m in proposal.HOLE.finditer(t)]
    if hole:
        block(f"-- Fill in before you send it: {', '.join(dict.fromkeys(hole))}")
    if a.kind == "progress":
        if a.sent:
            b["told"] = [e["id"] for e in b["log"]]
            keep(p, b)
            print("-- Marked as sent. The next message begins after this.")
        else:
            print("-- After you have sent it, run this again with --sent.")
    return 0


def do_track(a):
    p = Path(a.folder) / ".client-work" / "offers.json"
    data = read_json(p) if p.exists() else {"jobs": []}
    jobs, when = data["jobs"], a.date or today(a).isoformat()
    day(when, "--date")
    if not a.what:
        talk.offers(jobs, today(a))
        return 0
    if a.what == "add":
        if not a.to_state:
            die("Give the title: track add \"Booking app for a barber\" --on upwork")
        on = platform(a.on or "direct")
        cur = a.currency or about_me(a.folder).get("currency") or ""
        if a.price is not None:
            number(a.price, "--price")
            if not cur:
                die("In which currency? Add --currency USD")
        j = {"id": quote.short_id(a.to_state.lower(), on["key"]), "title": a.to_state, "on": on["key"], "price": a.price, "cur": cur, "cost": str(number(a.cost, "--cost")) if a.cost else None, "steps": [["sent", when]]}
        if any(x["id"] == j["id"] for x in jobs):
            print(f"[{j['id']}] is in the list already. Nothing was added.")
            return 0
        jobs.append(j)
        print(f"[{j['id']}] sent on {when}")
    else:
        j = next((x for x in jobs if x["id"] == a.what), None)
        if not j:
            die(f"There is no offer with the ID {a.what}")
        if a.to_state == "followup":
            j["followed"] = when
        elif a.to_state in talk.STATES:
            if j["steps"][-1][0] == a.to_state:
                print("Nothing new.")
                return 0
            j["steps"].append([a.to_state, when])
        else:
            die(f"Use one of: followup, {', '.join(talk.STATES)}")
        if a.why:
            j["why"] = a.why.strip().lower()
        print(f"[{j['id']}] {a.to_state} on {when}")
    keep(p, data)
    return 0


class Parser(argparse.ArgumentParser):
    def error(self, message):  # argparse would end with 2, but here 2 means BLOCK
        self.print_usage(sys.stderr)
        self.exit(3, f"ERROR: {message}\n")


def main(argv=None):
    ap = Parser(prog="client.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True, metavar="COMMAND")

    def cmd(name, fn, help_):
        s = sub.add_parser(name, help=help_)
        s.add_argument("--today", help=argparse.SUPPRESS)
        s.set_defaults(fn=fn)
        return s

    on = ", ".join(RULES["platforms"])
    s = cmd("start", start, "make me.json and an empty list")
    s.add_argument("folder")
    s = cmd("brief", do_brief, "read a job post")
    s.add_argument("file"), s.add_argument("--on", help=on), s.add_argument("--make", metavar="QUOTE.json", help="write a quote file to fill in"), s.add_argument("--title")
    s = cmd("quote", do_quote, "price, dates, payments")
    s.add_argument("file"), s.add_argument("--brief"), s.add_argument("--page", action="store_true", help="write the page for the client")
    s = cmd("check", do_check, "check a text before you send it")
    s.add_argument("file"), s.add_argument("--brief"), s.add_argument("--quote"), s.add_argument("--on", help=on), s.add_argument("--limit", type=int, help="most characters")
    s.add_argument("--mail", action="store_true", help="a cold e-mail"), s.add_argument("--to", metavar="COUNTRY", help=", ".join(RULES["email"])), s.add_argument("--message", action="store_true", help="a message in a running project")
    s.add_argument("--old", action="store_true", help="compare with the other .txt files in the folder")
    s = cmd("leads", do_leads, "clean and rank a list of businesses")
    s.add_argument("file"), s.add_argument("--out"), s.add_argument("--top", type=int, default=10)
    s = cmd("accept", accept, "the client said yes")
    s.add_argument("file")
    s = cmd("change", do_change, "price of a new wish")
    s.add_argument("file"), s.add_argument("change"), s.add_argument("--agreed", action="store_true")
    s = cmd("log", do_log, "write into the diary")
    s.add_argument("file")
    for x in ("done", "next", "need", "by", "risk"):
        s.add_argument("--" + x)
    s.add_argument("--hours"), s.add_argument("--part", type=int)
    s = cmd("status", do_status, "hours, changes and diary")
    s.add_argument("file")
    s = cmd("message", do_message, "draft of a message")
    s.add_argument("file"), s.add_argument("kind", choices=list(talk.KINDS)), s.add_argument("--part", type=int), s.add_argument("--sent", action="store_true")
    s = cmd("track", do_track, "all offers")
    s.add_argument("what", nargs="?", help="add, or the ID of an offer"), s.add_argument("to_state", nargs="?", metavar="TITLE or STEP", help="with add: the title. With an ID: followup, " + ", ".join(talk.STATES))
    s.add_argument("--on", help=on), s.add_argument("--price"), s.add_argument("--currency"), s.add_argument("--cost"), s.add_argument("--why"), s.add_argument("--date"), s.add_argument("--folder", default=".")
    a = ap.parse_args(argv)
    try:
        return a.fn(a)
    except Stop as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 3
    except BrokenPipeError:  # the output goes into a program like head, which has seen enough
        sys.stdout = None
        return 0


if __name__ == "__main__":
    for x in (sys.stdout, sys.stderr):
        if hasattr(x, "reconfigure"):
            x.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
