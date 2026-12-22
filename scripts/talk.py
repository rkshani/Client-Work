"""The diary of a running project, messages made from it, and the list of all offers."""
from decimal import Decimal
from common import block, day, die, hours, money, nice, number, rounded, short_id, span
import quote

KINDS = {
    "kickoff": "the first message after the yes", "progress": "what is done, what comes next, what you need", "waiting": "the client must do something", "late": "it will take longer",
    "newwish": "the client asks for more than agreed", "handover": "a part or everything is ready", "payment": "a part is ready and not paid", "followup": "no answer to the offer", "decline": "you do not take the job",
}


def entry(book, a, today):
    e = {k: v for k, v in (("done", a.done), ("next", a.next), ("need", a.need), ("by", a.by), ("risk", a.risk), ("part", a.part)) if v}
    if a.by:
        day(a.by, "--by")
    if a.hours is not None:
        e["hours"] = str(number(a.hours, "--hours"))
    if not e:
        die("Nothing to write down. Use --done, --next, --need, --risk or --hours")
    e["date"] = today.isoformat()
    e["id"] = short_id(sorted(e.items()))
    if any(x["id"] == e["id"] for x in book["log"]):
        return None
    book["log"].append(e)
    return e


def used(book):
    out = {}
    for e in book["log"]:
        if e.get("hours"):
            p = int(e.get("part") or 0)
            out[p] = out.get(p, Decimal(0)) + Decimal(e["hours"])
    return out


def status(q, r, book):
    print(f"\n{q['title']}")
    if book.get("accepted"):
        print(f"  Accepted on {nice(day(book['accepted'], 'accepted'))}: {span(*r['total'], lambda x: money(x, r['cur']))}")
    lo = hi = Decimal(0)
    for c in book["changes"]:
        lo, hi = lo + Decimal(c["pay"][0]), hi + Decimal(c["pay"][1])
        print(f"  Change {c['no']}, {c['title']}: {quote.signed(Decimal(c['pay'][0]), Decimal(c['pay'][1]), lambda x: money(x, r['cur']))}")
    if book["changes"]:
        print(f"  Now: {span(r['total'][0] + lo, r['total'][1] + hi, lambda x: money(x, r['cur']))}")
    u = used(book)
    if u:
        total = sum(u.values())
        extra = [sum((Decimal(c["hours"][k]) for c in book["changes"]), Decimal(0)) for k in (0, 1)]
        a, b = r["lo"] + r["slo"] + extra[0], r["hi"] + r["shi"] + extra[1]
        print(f"\n  Hours used: {hours(total)}. Planned: {span(a, b, hours)}.")
        for s in r["stones"]:
            if s["no"] in u:
                x = u[s["no"]]
                word = "" if x <= s["hi"] else f"  OVER by {hours(x - s['hi'])}"
                print(f"    {s['no']}. {s['name']}: {hours(x)} of {span(s['lo'], s['hi'], hours)}{word}")
        if total > b:
            block(f"The work took {total / ((a + b) / 2):.1f} times the middle of your estimate so far. Tell the client today if this changes the date, and use this number for your next quote.", "  ")
    open_ = [e for e in book["log"] if e.get("need")]
    if open_:
        e = open_[-1]
        print(f"\n  Last thing you needed from the client ({e['date']}): {e['need']}" + (f", by {e['by']}" if e.get("by") else ""))
    print(f"\n  Diary: {len(book['log'])} " + ("entry" if len(book["log"]) == 1 else "entries"))
    for e in book["log"][-6:]:
        bits = [f"{k}: {e[k]}" for k in ("done", "next", "need", "risk") if e.get(k)] + ([f"{e['hours']} h"] if e.get("hours") else [])
        block(f"{e['date']}  " + "; ".join(bits), "    ", "                ")


def message(kind, q, r, book, today, part=None, me=None):
    """Only facts from the quote and the diary. What is not known stays an empty place that `check` refuses."""
    who = str(q.get("client") or "[name]")
    cur = r["cur"]
    m = lambda x: money(x, cur)
    log = book["log"]
    last = lambda k: next((e for e in reversed(log) if e.get(k)), None)
    s = next((s for s in r["stones"] if part and s["no"] == int(part)), None)
    if part and not s:
        die(f"There is no part {part}")
    need, risk, nxt = last("need"), last("risk"), last("next")
    by = lambda e: f" by {nice(day(e['by'], 'by'))}" if e and e.get("by") else ""
    sign = f"\n\nBest regards\n{q.get('from') or (me or {}).get('name') or '[your name]'}"
    t = [f"Hello {who},"]
    if kind == "kickoff":
        one = r["stones"][0]
        t.append(f"thank you for the yes. I begin with \"{one['name']}\"" + (f" on {nice(r['start'])}." if r["start"] else "."))
        t.append("It is finished when: " + (one["done_when"] or "[how both can check it]"))
        if q.get("client_gives"):
            t.append("To begin, I need from you:\n" + "\n".join("- " + str(x) for x in q["client_gives"]))
        t.append("You get a short message from me every [weekday]: what is done, what comes next, and what I need. What is the best time for a question that cannot wait?")
    elif kind == "progress":
        cut = book.get("told")
        new = [e for e in log if e.get("done") and (not cut or e["id"] not in cut)]
        if not new:
            die("There is nothing new in the diary. First: log QUOTE --done \"...\"")
        t.append("Done since the last message:\n" + "\n".join("- " + e["done"] for e in new))
        t.append("Next: " + (nxt["next"] if nxt else "[next step]"))
        t.append(f"I need from you{by(need)}: {need['need']}" if need and need["id"] not in (cut or []) else "I need nothing from you at the moment.")
        if risk and risk["id"] not in (cut or []):
            t.append(f"One thing to know: {risk['risk']}")
    elif kind == "waiting":
        t.append(f"to go on I need: {need['need'] if need else '[what you need]'}")
        t.append((f"I asked for it on {nice(day(need['date'], 'date'))}. " if need else "") + "Until it is here, I work on [other part]. After that the work stands still, and the dates move by the same number of days.")
        t.append("Can you send it" + (by(need) or " by [day]") + "? If somebody else has it, tell me the name, and I ask there.")
    elif kind == "late":
        t.append(f"{chr(34) + s['name'] + chr(34) if s else 'this part'} will not be ready on {nice(s['ready'][1]) if s and 'ready' in s else '[old date]'}. The new date is [new date].")
        t.append(f"The reason: {risk['risk'] if risk else '[reason in one sentence]'}")
        t.append("What you can use before that: [what works already].\nWhat I do so that it does not happen again: [step].")
        t.append(("The price does not change." if r["kind"] == "fixed" else "[Does the price stay inside the agreed range? Say it here.]") + " Is there something on your side that depends on the old date?")
    elif kind == "newwish":
        t.append("good idea: [the new wish in one sentence]. It is not part of what we agreed, so here are two ways:")
        t.append("1. We add it. It costs [amount from the change command] and moves the date to [date].\n2. We finish the agreed version first, and look at it afterwards.")
        t.append("Which one is better for you? Until I hear from you, I go on with the agreed work.")
    elif kind == "handover":
        t.append(f"{(chr(34) + s['name'] + chr(34)) if s else 'the project'} is ready for you to test: [link].")
        t.append("What you can check:\n" + "\n".join("- " + (x["done_when"] or f"[check for {x['name']}]") for x in ([s] if s else r["stones"])))
        t.append(f"Please tell me within {r['check']} days what does not work as written there." if r["check"] else "Please tell me what does not work as written there.")
        t.append("What I know and did not solve yet: [open points, or: nothing]")
        if not s:
            t.append("You get: [code], [accounts and who owns them], [how to publish an update]." + (f" For {int(q['support_days'])} days from today I repair mistakes in the delivered work without extra cost." if q.get("support_days") else ""))
    elif kind == "payment":
        t.append(f"\"{s['name'] if s else '[part]'}\" is ready since [date]. The payment of {m(s['pay'][0]) if s and s['pay'][0] == s['pay'][1] else '[amount]'} is still open.")
        t.append("Is something missing on my side? If not, please [release the milestone / pay the invoice] by [day].")
        t.append("I begin the next part as soon as this one is paid.")
    elif kind == "followup":
        t.append(f"on [day] I sent you an offer for \"{q['title']}\".")
        t.append("One thing I thought about since then: [one useful idea about their project, not a reminder].")
        t.append("Is it still planned? A short \"later\" or \"no\" also helps me.")
    else:
        t.append(f"thank you for the details about \"{q['title']}\". I will not take it, because [true reason in one sentence].")
        t.append("What could help you: [a tip, a smaller step, or somebody who does this].")
    text = "\n\n".join(t) + sign + "\n"
    text = text.replace(f"Hello {who},\n\n{t[1]}", f"Hello {who},\n\n{t[1][0].upper()}{t[1][1:]}", 1)
    return text


# ------------------------------------------------------------------ all offers
NEXT = {"sent": "answered, won, lost or silent", "answered": "won, lost or silent", "won": "done or lost"}
STATES = ("sent", "answered", "won", "lost", "silent", "done")


def offers(jobs, today):
    if not jobs:
        print("\nNo offers yet. Add one: track add \"Title\" --on upwork --price 750")
        return
    print()
    for j in sorted(jobs, key=lambda j: j["steps"][-1][1], reverse=True)[:25]:
        st, d = j["steps"][-1][:2]
        old = (today - day(d, "date")).days
        todo = ""
        if st == "sent" and j["on"] in ("direct", "linkedin") and 4 <= old <= 21 and not j.get("followed"):
            todo = "  -> write one follow-up"
        elif st == "sent" and old > 21:
            todo = "  -> mark as silent"
        elif st == "answered" and old >= 3:
            todo = "  -> your turn? No step for " + str(old) + " days"
        print(f"  [{j['id']}] {st:<8} {d}  {j['title']}" + (f", {j['cur']} {j['price']}" if j.get("price") else "") + f", {j['on']}{todo}")
    print("\n  Where            sent  answered      won")
    for on in sorted({j["on"] for j in jobs}):
        js = [j for j in jobs if j["on"] == on]
        an = sum(any(s[0] in ("answered", "won", "done") for s in j["steps"]) for j in js)
        won = sum(any(s[0] in ("won", "done") for s in j["steps"]) for j in js)
        pc = lambda x: f"{x} ({round(100 * x / len(js))}%)"
        cost = sum(Decimal(str(j.get("cost") or 0)) for j in js)
        print(f"  {on:<15} {len(js):>5}  {pc(an):>8}  {pc(won):>7}" + (f"   cost {rounded(cost, Decimal('0.01'))}, {rounded(cost / an, Decimal('0.01'))} per answer" if cost and an else ""))
    why = {}
    for j in jobs:
        if j.get("why"):
            why[j["why"]] = why.get(j["why"], 0) + 1
    if why:
        block("Why it was lost: " + ", ".join(f"{k} ({v})" for k, v in sorted(why.items(), key=lambda x: -x[1])), "\n  ", "  ")
    if len(jobs) < 20:
        block(f"{len(jobs)} {'offer is' if len(jobs) == 1 else 'offers are'} too few to say what works. Look again after 20.", "\n  ", "  ")
