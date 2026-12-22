"""A raw list of businesses becomes a short list with proof: cleaned, without doubles, scored."""
import csv, datetime as dt, io, re
from common import RULES, block, die, read_text, short_id

FIELDS = {
    "name": "name company business company_name business_name title organization organisation brand shop",
    "website": "website url site domain web homepage company_website website_url link",
    "email": "email e_mail mail email_address contact_email emails",
    "phone": "phone telephone phone_number mobile tel contact_number",
    "country": "country country_code nation",
    "city": "city town location region state area address place",
    "category": "category niche industry type sector business_type categories",
    "seen": "seen observation problem pain issue friction finding what_i_saw evidence_text notes_problem",
    "source": "source source_url evidence proof proof_url seen_at found_at evidence_url",
    "date": "date checked seen_on date_checked checked_on last_checked date_seen",
    "service": "service offer my_service solution",
    "fit": "fit fit_score",
    "able": "able delivery feasibility deliver can_deliver delivery_score",
    "value": "value hypothesis benefit",
    "question": "question ask",
    "form": "legal_form form company_form company_type",
    "note": "note notes comment comments remark",
}
SHARED = re.compile(r"(?:^|\.)(facebook|instagram|linkedin|twitter|x|tiktok|youtube|linktr|google|goo|maps|yelp|tripadvisor|booking|airbnb|etsy|amazon|ebay|play|apps|wa|whatsapp|t|bit|beacons|carrd|wixsite|blogspot|wordpress|weebly|github|notion|canva|foodpanda|ubereats|deliveroo|treatwell|fresha|checkatrade|yell)\.(?:com|ee|gl|me|co|uk|co\.uk|be|ly|io|net|site|page|in|de|ie|at|ca)$", re.I)
FREE = re.compile(r"@(gmail|googlemail|yahoo|ymail|hotmail|outlook|live|icloud|me|aol|gmx|web|proton(mail)?|mail|yandex|btinternet)\.", re.I)
MONEYTALK = re.compile(r"\b(rich|wealthy|has (a )?(big |large |high )?budget|(big|large|high) budget|can afford|spends? (a lot|\W?\d)|makes? (a lot|\W?\d)|revenue (of|is)|turnover)\b", re.I)
TWO = {"co.uk", "org.uk", "com.au", "net.au", "co.nz", "com.pk", "com.br", "co.in", "co.za", "com.sg", "com.my", "ac.uk", "com.tr", "com.sa", "com.bh", "co.at", "or.at", "co.jp", "com.mx", "net.pk", "me.uk", "ltd.uk"}
NAMES = {"united states": "US", "usa": "US", "u.s.": "US", "u.s.a.": "US", "america": "US", "united kingdom": "GB", "uk": "GB", "england": "GB", "scotland": "GB", "wales": "GB", "great britain": "GB", "canada": "CA", "australia": "AU",
         "germany": "DE", "deutschland": "DE", "austria": "AT", "österreich": "AT"}
COMPANY = re.compile(r"\b(ltd|limited|llp|plc|cic|inc|llc|gmbh|corp|corporation|pty)\b", re.I)
HEAD = ["rank", "score", "name", "website", "country", "city", "category", "seen", "source", "date", "service", "fit", "proof", "able", "email", "contact_rule", "question", "places", "state", "why", "id"]
TEMPLATE = ["name", "website", "email", "country", "city", "category", "legal_form", "seen", "source", "date", "service", "fit", "able", "question", "note"]


def key(h):
    return re.sub(r"\W+", "_", h.strip().lower()).strip("_")


def load(name):
    text = read_text(name)
    if not text.strip():
        die(f"{name} is empty")
    head = text.split("\n", 1)[0]
    sep = max(",;\t|", key=head.count)
    r = list(csv.reader(io.StringIO(text), delimiter=sep))
    names = [key(h) for h in r[0]]
    at = {}
    for f, all_ in FIELDS.items():
        for a in [f, *all_.split()]:
            if a in names and names.index(a) not in at.values():
                at[f] = names.index(a)
                break
    if "name" not in at and "website" not in at:
        die(f"{name}: no column for the name or the website. Columns: {', '.join(r[0][:12])}")
    rows = []
    for n, x in enumerate(r[1:], 2):
        if any(c.strip() for c in x):
            rows.append({**{f: " ".join(x[i].split()) if i < len(x) else "" for f, i in at.items()}, "row": n})
    used = {names[i] for i in at.values()}
    return rows, sorted(at), [h for h in names if h and h not in used]


def domain(url):
    """'https://www.Shop.co.uk/x' -> 'shop.co.uk'. A page at Facebook or Etsy is no own domain."""
    u = re.sub(r"^\w+://", "", url.strip().lower()).split("/")[0].split("?")[0].split("@")[-1].split(":")[0].strip(".")
    if not re.fullmatch(r"[\w-]+(\.[\w-]+)+", u) or SHARED.search(u):
        return ""
    p = u.split(".")
    return ".".join(p[-3:] if ".".join(p[-2:]) in TWO else p[-2:])


def core(name):
    n = re.sub(r"\([^)]*\)|\s[-–|,@].*$", " ", name.lower())
    n = COMPANY.sub(" ", n)
    return " ".join(w for w in re.findall(r"\w+", n) if w not in ("the", "and", "of", "co", "company", "official"))


def same_name(a, b):
    a, b = set(core(a).split()), set(core(b).split())
    return not a or not b or len(a & b) >= max(1, (min(len(a), len(b)) + 1) // 2)


def country(x):
    c = x.get("country", "").strip()
    return NAMES.get(c.lower(), c.upper() if len(c) == 2 else c)


def when(t):
    for f in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y", "%d %B %Y", "%d %b %Y", "%B %d, %Y"):
        try:
            return dt.datetime.strptime(t.strip(), f).date()
        except ValueError:
            pass
    return None


def mark(x):
    m = re.match(r"\s*([012])(\.0)?\s*$", x or "")
    return int(m.group(1)) if m else None


def merge(rows):
    """One business, one line. Same domain with a very different name stays apart and is marked."""
    out, doubles, chains = [], 0, 0
    index = {}
    for r in rows:
        d = domain(r.get("website", ""))
        r["domain"] = d
        place = r.get("city", "").lower()
        keys = [("d", d)] if d else [("n", core(r.get("name", "")), place)] if core(r.get("name", "")) else []
        hit = next((o for k in keys for o in index.get(k, []) if same_name(o.get("name", ""), r.get("name", ""))), None)
        if hit:
            doubles += 1
            if place and place not in hit["cities"]:
                hit["cities"].append(place)
            for f, v in r.items():
                if v and not hit.get(f):
                    hit[f] = v
            a, b = when(hit.get("date", "")), when(r.get("date", ""))
            if r.get("seen") and b and (not a or b > a):
                hit.update({f: r[f] for f in ("seen", "source", "date") if r.get(f)})
            continue
        r["cities"] = [place] if place else []
        for k in keys:
            for o in index.get(k, []):
                o["twin"], r["twin"] = r.get("name"), o.get("name")
            index.setdefault(k, []).append(r)
        out.append(r)
    chains = sum(len(o["cities"]) > 2 for o in out)
    return out, doubles, chains


def rule(r, c):
    """May you write an e-mail to them without asking?"""
    e = RULES["email"].get(c)
    if not r.get("email"):
        return "no address"
    if not e:
        return "look up the rule for " + (c or "this country")
    if e["cold"] == "no":
        return "no cold e-mail"
    if e["cold"] == "companies":
        if re.search(r"\b(sole|self|freelance|partnership|individual)\b", r.get("form", ""), re.I):
            return "no, ask first (no company in the sense of the law)"
        return "yes, with a way to say stop" if COMPANY.search(r.get("name", "") + " " + r.get("form", "")) else "only if it is a company (Ltd, LLP), not a sole trader"
    if e["cold"] == "published":
        return "only if they published it for this; save the page"
    return "yes, with postal address and a way to say stop"


def work(rows, me, today, fresh=90):
    avoid = [str(a).lower() for a in me.get("avoid") or []]
    want, places = [str(a).lower() for a in me.get("niches") or []], [NAMES.get(str(a).lower(), str(a).upper() if len(str(a)) == 2 else str(a)).lower() for a in me.get("countries") or []]
    n = {"rows": len(rows), "avoid": 0, "country": 0, "niche": 0, "nothing": 0}
    left = []
    for r in rows:
        if not r.get("name") and not domain(r.get("website", "")):
            n["nothing"] += 1
        elif any(re.search(rf"(?<!\w){re.escape(a)}(?!\w)", f"{r.get('name', '')} {domain(r.get('website', ''))} {r.get('website', '')}".lower()) for a in avoid):
            n["avoid"] += 1
        elif places and r.get("country") and country(r).lower() not in places:
            n["country"] += 1
        elif want and r.get("category") and not any(w in r["category"].lower() for w in want):
            n["niche"] += 1
        else:
            left.append(r)
    out, n["doubles"], n["chains"] = merge(left)
    for r in out:
        c, lack, why = country(r), [], []
        d = when(r.get("date", ""))
        for f, t in (("seen", "what you saw"), ("source", "where you saw it"), ("date", "the date")):
            if not r.get(f):
                lack.append(t)
        if r.get("date") and not d:
            lack.append(f"a date that can be read ('{r['date']}')")
        if r.get("source") and not re.search(r"\w\.\w|https?:", r["source"]):
            lack.append("a source with a link")
        if not r.get("service"):
            lack.append("one service of yours")
        age = (today - d).days if d else None
        if age is not None and age < 0:
            lack.append("a date that is not in the future")
        proof = 0 if [x for x in lack if "service" not in x] else 2 if age <= fresh else 1
        fit, able = mark(r.get("fit")), mark(r.get("able"))
        if fit is None:
            lack.append("fit (0, 1 or 2)")
        if able is None:
            lack.append("able (0, 1 or 2)")
        if age is not None and age > fresh:
            why.append(f"seen {age} days ago, look again")
        if r.get("twin"):
            why.append(f"same website as {r['twin']}, find out if it is the same owner")
        if MONEYTALK.search(" ".join(r.get(f, "") for f in ("seen", "note", "value"))):
            why.append("says something about their money without a proof; do not use it")
        if r.get("email") and FREE.search(r["email"]):
            why.append("the address looks private; use it only if the business itself shows it")
        if len(r["cities"]) > 2:
            why.append(f"{len(r['cities'])} places; the head office decides, not the shop")
        r.update(country=c, proof=proof, fit=fit, able=able, contact_rule=rule(r, c), id=short_id(r["domain"] or core(r.get("name", "")) + "|" + r.get("city", "").lower(), core(r.get("name", ""))), places=len(r["cities"]) or 1)
        if lack:
            r.update(state="not ranked", score="", why="missing: " + ", ".join(lack) + ("; " + "; ".join(why) if why else ""))
        elif not fit or not able:
            r.update(state="no match", score=fit + proof + able, why="; ".join((["does not fit your service"] if not fit else []) + (["you cannot deliver it now"] if not able else []) + why))
        else:
            r.update(state="look first" if r.get("twin") else "ready", score=fit + proof + able, why="; ".join(why))
    order = {"ready": 0, "look first": 1, "not ranked": 2, "no match": 3}
    out.sort(key=lambda r: (order[r["state"]], -(r["score"] or 0), -(r["fit"] or 0), -(r["proof"] or 0), core(r.get("name", "")), r["id"]))
    k = 0
    for r in out:
        r["rank"] = ""
        if r["state"] in ("ready", "look first"):
            k += 1
            r["rank"] = k
    return out, n


def table(out):
    s = io.StringIO()
    w = csv.writer(s, lineterminator="\n")
    w.writerow(HEAD)
    for r in out:
        # A cell that begins with = or + would run as a formula in Excel.
        w.writerow([("'" + v if (v := str(r.get(h, "") if r.get(h) is not None else ""))[:1] in "=+-@" and v[:1] else v) for h in HEAD])
    return s.getvalue()


def show(out, n, unused, top):
    by = {s: sum(r["state"] == s for r in out) for s in ("ready", "look first", "not ranked", "no match")}
    print(f"\n{n['rows']} lines, {len(out)} different businesses.")
    for k, t in (("doubles", "Doubles, joined"), ("chains", "Chains with more than two places"), ("avoid", "On your avoid list"), ("country", "In another country"), ("niche", "In another branch"), ("nothing", "Without a name and a website")):
        if n[k]:
            print(f"  {t}: {n[k]}")
    print(f"  Ready: {by['ready']}. Look first: {by['look first']}. Not ranked: {by['not ranked']}. No match: {by['no match']}.")
    if unused:
        block("Columns that were not used: " + ", ".join(unused[:15]), "  ")
    if by["ready"] + by["look first"]:
        print("\nShort list (fit + proof + able, 6 is the most)")
        for r in [r for r in out if r["rank"]][:top]:
            block(f"{r['rank']}. {r.get('name') or r['domain']}, {r['score']} of 6: {r['seen']}", "  ", "     ")
            block(f"Offer: {r['service']}. E-mail: {r['contact_rule']}.", "     ")
            if r["why"]:
                block("Careful: " + r["why"], "     ")
    lack = {}
    for r in out:
        if r["state"] == "not ranked":
            for x in re.sub(r"^missing: ", "", r["why"].split(";")[0]).split(", "):
                lack[x] = lack.get(x, 0) + 1
    if lack:
        block("Missing for a ranking: " + ", ".join(f"{k} ({v})" for k, v in sorted(lack.items(), key=lambda x: -x[1])[:6]) + ". Nothing is guessed.", "\n", "")
