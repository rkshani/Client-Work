"""Check a proposal, a cold e-mail or a message before it is sent."""
import re
from decimal import Decimal
from common import Found, RULES, money, said_no
from brief import NUM, amounts, orders, questions
import promises

MAIL = re.compile(r"[\w.+-]+\s?(?:@|\(at\)|\[at\])\s?[\w-]+(?:\.|\s?\(dot\)\s?|\s?\[dot\]\s?)[a-z]{2,}", re.I)
PHONE = re.compile(r"(?<![\w.,/-])(?:\+|00)\d[\d ().-]{7,16}\d(?![\w,])|(?<![\w.,/-])0\d{2,4}[ -]?\d{6,8}(?!\w)")
CHAT = re.compile(r"\b(telegram|whats ?app|skype|discord|wechat|viber|google meet|zoom\.us|calendly)\b", re.I)
LINK = re.compile(r"\b(?:https?://|www\.)\S+|(?<![@\w.])[\w-]+\.(?:com|net|org|io|dev|app|me|co|pk)(?:/\S*)?\b", re.I)
OWN = re.compile(r"(?:play|apps)\.(?:google|apple)\.com|upwork\.com|fiverr\.com|airtasker\.com", re.I)
HOLE = re.compile(r"\[[A-Za-z][^\]\n]{1,90}\](?!\()|\{\{?[^}\n]{1,40}\}?\}|<(?:name|client|company|project|your)[^>\n]{0,30}>|\b(?:XXX+|TBD|lorem ipsum)\b|_{4,}")
CLAIM = re.compile(rf"(?<![\w.,$€£])(?:over |more than |around )?(?:{NUM})\s?(?:k|m|million|thousand|lakh)?\s?\+?\s?(?:%|percent)?\s?(?:happy |satisfied |successful(?:ly)? |completed |published |active |downloaded |monthly |daily )*(?:years?|apps?|projects?|clients?|customers?|users?|downloads?|installs?|reviews?|countries|websites?|stores?)\b(?: of experience)?", re.I)
MADE = re.compile(r"\b(?:i|we)(?:'ve| have)? (?:just |already |also |recently |once )?(?:built|made|developed|created|shipped|published|delivered|worked on|launched|designed|fixed) [^.!?\n]{3,120}|\bmy (?:last|recent|previous) (?:app|project|client)\b[^.!?\n]{0,120}", re.I)
TITLES = re.compile(r"\b(top[- ]rated(?: plus)?|rising talent|level (?:one|two|1|2) seller|google certified|certified (?:\w+ )?(?:developer|expert|partner)|award[- ]winning|number one|#1|expert[- ]vetted)\b", re.I)
SMALL = set("the a an and or for with from that this your you our are have has will can need want app apps mobile project job work developer looking someone who what when where which into about there their them they would should could must very also just only like more than other some any all new good best please android ios flutter react native web website build make create".split())


def words(t):
    return {w for w in re.findall(r"[a-z][a-z'-]{3,}", t.lower()) if w not in SMALL}


def stem(w):
    return re.sub(r"(ings?|ed|ers?|ies|es|s|y)$", "", w)


def sentences(t):
    return [s for s in re.split(r"(?<=[.!?:])\s+|\n+", t.strip()) if s.strip()]


def pieces(t):
    w = re.findall(r"\w+", t.lower())
    return {" ".join(w[i:i + 5]) for i in range(len(w) - 4)}


def alike(a, b):
    a, b = pieces(a), pieces(b)
    return len(a & b) / min(len(a), len(b)) if a and b else 0


def check(text, on=None, brief=None, quoted=None, me=None, country=None, old=(), limit=None, kind="proposal"):
    """quoted: result of quote.compute. old: [(name, text)] of former proposals. kind: proposal, mail or message."""
    f, me, n = Found(), me or {}, len(text.strip())
    hard = limit or (on or {}).get("limit")
    if hard and n > hard:
        sure = limit or on.get("limit_sure", True)
        f.add("BLOCK" if sure else "FIX SOON", "P-01", f"{n} characters. The limit is {hard}{'' if sure else ' as far as known'}, so {n - hard} must go." + (f" {on['note']}" if on and on.get("note") and not limit else ""), "Take out sentences about yourself first.")
    if kind != "message" or (on or {}).get("contact") == "always":
        contact(f, text, on)
    for m in HOLE.finditer(text):
        f.add("BLOCK", "P-03", f"An empty place of a template is still there: {m.group(0)}")
    numbers(f, text, quoted, brief, kind == "message")
    if on and on.get("total_only") and re.search(r"\bper hour\b|/ ?hr\b|/ ?hour\b|\bhourly\b|\b(price|quote|cost) (later|after|once|when|depends)\b", text, re.I):
        f.add("BLOCK", "P-05", f"{on['name']} wants the full price in the offer. {on['pay']}", "Give one total.")
    if brief:
        first, word = orders(brief)
        if first and not re.match(rf"\W*{re.escape(first)}\b", text.strip(), re.I):
            f.add("BLOCK", "P-06", f"The client asked you to begin with \"{first}\". Without it the answer is thrown away.")
        if word and not re.search(rf"(?<!\w){re.escape(word)}(?!\w)", text, re.I):
            f.add("BLOCK", "P-06", f"The client asked for \"{word}\" in the answer. It is not there.")
        for q in questions(brief):
            keys = {stem(w) for w in words(q)}
            if keys and not keys & {stem(w) for w in words(text)}:
                f.add("FIX SOON", "P-07", f"The client asked: \"{q}\" No word of it is in your text.", "Answer it, also when the answer is no.")
    if kind == "proposal":
        opening(f, text, brief)
        asked = [s for s in sentences(text) if s.strip().endswith("?")]
        if not asked:
            f.add("FIX SOON", "P-10", "There is no question. A client can read it and has no reason to answer.", "End with one question that only this project needs, and that is easy to answer.")
        elif len(asked) > 4:
            f.add("GOOD TO KNOW", "P-10", f"{len(asked)} questions feel like homework.", "Keep the one or two that change the price.")
    for name, seen, why, better, _ in promises.promises(text):
        f.add("FIX SOON", "P-11", f"\"{seen}\": {why}", better)
    claims(f, text, me)
    hollow = promises.empty_words(text)
    if hollow:
        f.add("FIX SOON" if len(hollow) > 2 else "GOOD TO KNOW", "P-13", "Words that every other offer has too: " + ", ".join(f"\"{s[:60]}\"" for _, s in hollow[:6]) + ".", "Say in place of each one what you did, in which app, with which result.")
    if kind == "proposal" and n > 0:
        i, you = len(re.findall(r"\b(i|me|my|mine|we|our|us)\b", text, re.I)), len(re.findall(r"\b(you|your|yours)\b", text, re.I))
        if i > 6 and i > 3 * max(you, 1):
            f.add("GOOD TO KNOW", "P-14", f"\"I\" and \"my\" stand {i} times in the text, \"you\" and \"your\" {you} times.", "Begin sentences with their product, their users or their day.")
    long_ = [p for p in re.split(r"\n\s*\n", text) if len(p.split()) > 90]
    if long_:
        f.add("GOOD TO KNOW", "P-15", f"A paragraph has {max(len(p.split()) for p in long_)} words. On a phone this is a wall.", "Two or three sentences for each paragraph.")
    for name, t in old:
        a = alike(text, t)
        if a > 0.6:
            f.add("FIX SOON", "P-16", f"{round(a * 100)}% is the same as {name}.", "Clients and platforms see copied texts. Write at least the first part and the plan new.")
            break
    if kind == "mail":
        mail(f, text, country)
    return f


def contact(f, text, on):
    rule = (on or {}).get("contact", "ok")
    if rule == "ok":
        return
    seen = [m.group(0) for r in (MAIL, PHONE) for m in r.finditer(text)]
    seen += [m.group(0) for m in CHAT.finditer(text) if re.search(r"\b(on|via|by|through|over|at|my|me|id|:)\s*$|\b(contact|write|message|text|call|reach|talk|chat)\b[^.\n]{0,30}$", text[:m.start()], re.I) and not said_no(text, m.start())]
    clean = MAIL.sub(" ", text)
    links = [m.group(0).rstrip(".,)") for m in LINK.finditer(clean) if not OWN.search(m.group(0))]
    if on["key"] == "airtasker":
        seen += links
        links = []
    if seen:
        f.add("BLOCK", "P-02", f"Contact details: {', '.join(dict.fromkeys(seen))}. {on['contact_text']}", "Take them out. Everything goes through the chat of the platform.")
    if links:
        f.add("GOOD TO KNOW", "P-02", f"Look at the linked page: {', '.join(dict.fromkeys(links))}. An e-mail address or a contact form there can count as contact details on {on['name']}.")


def numbers(f, text, r, brief, later):
    if not r:
        return
    ok = {r["rate"], *r["total"], *r["deposit"], r["low"], r["high"], sum(r["total"]) / 2}
    for s in r["stones"]:
        ok.update(s["pay"])
    ok.update(e["amount"] for e in r["extras"])
    for w in [*r["work"], *r["optional"]]:
        ok.update((w["lo"] * r["rate"], w["hi"] * r["rate"]))
    for a in amounts(brief or ""):
        ok.update(a[1:3])  # "for your $1,500 I would begin with ..."
    for cur, lo, hi, _, at, seen in amounts(text):
        if cur != r["cur"]:
            f.add("BLOCK", "P-04", f"\"{seen}\" is in {cur}, the quote is in {r['cur']}.")
        elif not {lo, hi} <= ok:
            f.add("GOOD TO KNOW" if later else "BLOCK", "P-04", f"\"{seen}\" is not in the quote. There the price is {money(r['total'][0], cur)}" + (f" to {r['total'][1]:,.0f}" if r["total"][0] != r["total"][1] else "") + ".", "Is it from the change command? Then it is fine." if later else "Take the number from the quote, or change the quote first.")
    weeks = [Decimal(s) / 7 for s in r["stones"][-1]["days"]]
    for m in re.finditer(r"\b(?:in|within|takes?|needs?|about|around|ready (?:in|after))\s+(?:about |around |only )?(\d+)(?:\s?(?:-|–|to)\s?(\d+))?\s+(days?|weeks?|months?)\b", text, re.I):
        unit = {"d": Decimal(1) / 7, "w": Decimal(1), "m": Decimal("4.35")}[m.group(3)[0].lower()]
        last = Decimal(m.group(2) or m.group(1)) * unit
        line = re.split(r"[.!?\n]", text[:m.start()])[-1] + re.split(r"[.!?\n]", text[m.start():])[0]
        part = re.search(r"\b(part|phase|step|milestone|first|version|stage)\b", line, re.I)
        if last * 7 < r["stones"][0 if part else -1]["days"][0]:
            f.add("FIX SOON", "P-04", f"\"{m.group(0)}\", but by the quote it takes {weeks[0]:.1f} to {weeks[1]:.1f} weeks.", "Use the dates of the quote, or say which part is ready then.")


def opening(f, text, brief):
    s = sentences(re.sub(r"^\W*(hi|hello|hey|dear)\b[^\n.!?:]{0,40}[,!.:\n]", "", text.strip(), flags=re.I))
    if not s:
        return
    start = " ".join(s[:2])
    if re.match(r"\W*(i|i'm|i've|my name|we|as an?|with (over|more than|\d)|myself|this is)\b", start, re.I):
        f.add("FIX SOON", "P-08", f"It begins with you: \"{' '.join(start.split()[:9])} ...\". The client sees this line first, next to many others that begin the same way.",
              "Begin with their problem in one sentence, then what you would do first.")
    elif brief:
        same = {stem(w) for w in words(brief)} & {stem(w) for w in words(" ".join(text.split()[:45]))}
        if len(same) < 2:
            f.add("FIX SOON", "P-08", "The first lines could stand in an answer to any other job.", "Name one thing that is only in this brief.")


def claims(f, text, me):
    proof = me.get("proof") or []
    have = " ".join(str(p.get("claim", "")) + " " + str(p.get("link", "")) if isinstance(p, dict) else str(p) for p in proof)
    digits = lambda t: {x.replace(",", "").lower() for x in re.findall(r"\d[\d,.]*\d|\d", t)}
    seen = [m.group(0).strip() for m in CLAIM.finditer(text) if not re.search(r"\b(in|within|takes?|for|after|by|first|to|up to|the)\s*$", text[:m.start()], re.I)]
    seen = [s for s in seen if not digits(s) <= digits(have)] + [m.group(0) for m in TITLES.finditer(text) if m.group(0).lower() not in have.lower()]
    if seen:
        f.add("FIX SOON", "P-12", "Claims without a proof in me.json: " + ", ".join(f"\"{s}\"" for s in dict.fromkeys(seen)) + ".", "Is it true today, and can you show it? Then write it into me.json. If not, take it out.")

    known = {stem(w) for w in words(have)}
    for m in MADE.finditer(text):
        w = {stem(x) for x in words(m.group(0))} - {"built", "made", "develop", "creat", "shipp", "publish", "deliver", "last", "recent", "previou", "work", "launch", "similar", "sam", "exactl"}
        if len(w & known) < min(2, len(w) or 1):
            f.add("FIX SOON", "P-12", f"\"{' '.join(m.group(0).split()[:16])}\" is not in the proof list of me.json.", "Only the user knows if this is true. Never send invented experience: the first call with the client ends it.")


def mail(f, text, country):
    if not country:
        f.add("FIX SOON", "P-17", "The country of the receiver is not known, and the rules are very different.", "Use --to with " + ", ".join(RULES["email"]) + ".")
        return
    c = RULES["email"].get(country.upper().replace("UK", "GB"))
    if not c:
        f.add("FIX SOON", "P-17", f"The rules of {country} are not in the list.", "Look them up first. In most of Europe the rule is: ask before you send advertising.")
        return
    if c["cold"] == "no":
        f.add("BLOCK", "P-17", f"{c['name']}: {c['text']}", f"Do not send this to someone who did not ask for it. {c['page']}")
        return
    f.add("GOOD TO KNOW", "P-17", f"{c['name']}: {c['text']}", c["page"])
    if not re.search(r"\b(stop|unsubscribe|opt.?out|no longer|not (interested|relevant)|(don'?t|do not) (want|write)|remove)\b", text, re.I):
        f.add("BLOCK", "P-17", "There is no way to say stop.", "One sentence is enough: \"If this is not for you, answer with stop, and I will not write again.\"")
    if country.upper() in ("US", "CA") and not re.search(r"\b\d{1,5}\b[^\n]{0,60}\b(street|st|road|rd|avenue|ave|floor|block|sector|suite|box|lane|markaz|house|plaza|building)\b|\b(street|road|avenue|floor|block|sector|suite|p\.? ?o\.? box|house|office|flat|plot|shop)\b[^\n]{0,60}\d", text, re.I):
        f.add("BLOCK", "P-17", "There is no postal address. The law there asks for one.", "Put it into the signature. A registered post box is fine.")
    if re.search(r"^\W*subject:\s*(re|fw|fwd):", text, re.I | re.M):
        f.add("BLOCK", "P-17", "The subject acts as if you had talked before.", "Write what the mail is about.")
