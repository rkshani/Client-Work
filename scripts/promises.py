"""Words that cost money or trust. Used for proposals, quotes and messages."""
import re

# (code word, pattern, why, better)
PROMISES = [
    ("unlimited changes", r"\bunlimited (revisions?|changes?|edits?|support|updates?)\b|\b(as many|all) (revisions|changes) (as you|you) (want|need|like)|\bany changes you (want|need|like)", "Nobody can price this. The work never ends.", "Name a number: \"two rounds of changes for each part\"."),
    ("until you are happy", r"\b(until|till) (you('re| are)?|the client is|it is) (\w+ )?(satisfied|happy|perfect)\b|\b100 ?% (client |customer )?satisfaction\b|\bsatisfaction (is )?guarantee", "\"Happy\" has no end and cannot be checked.", "Say when the work counts as finished, with a list both can check."),
    ("free support", r"\b(free|lifetime|life.?long) (\w+ )?(support|maintenance|updates|bug.?fix\w*|hosting)\b|\bsupport (for )?(free|forever|lifetime)\b", "Without an end and a limit this is unpaid work for years.", "\"For 30 days after delivery I repair mistakes in the delivered work, free of charge. New wishes are priced apart.\""),
    ("long warranty", r"\b(\d+|one|two|six|twelve)[ -]?(years?|months?)['’]?s?( of)? (\w+ )?(warranty|guarantee|maintenance)\b", "Phones, stores and libraries change in this time. That is not your mistake, but it reads like your duty.", "Limit it to mistakes in the delivered work, and offer the rest as monthly paid care."),
    ("no bugs", r"\b(bug|error|crash)[ -]?free\b|\bno (bugs|errors|crashes)\b|\bzero (bugs|errors|crashes)\b|\bwithout any (bugs|errors)\b", "Nobody can promise that.", "Say how you test, and what happens when a mistake is found."),
    ("others decide", r"\bguarantee\w*[^.\n]{0,40}\b(approv\w+|rank\w*|downloads|installs|sales|users|first page|results|leads)\b|\b(approval|ranking|first page|#1)[^.\n]{0,25}\bguarantee", "The store, the search engine or the customers decide that, not you.", "Promise your part: \"I prepare the app by the rules of the store and answer a refusal\"."),
    ("within the budget", r"\bwithin (your|the|any) budget\b|\b(your|any) budget (is|works|will be) (fine|ok|okay|good)\b|\bbudget is (no|not a) (problem|issue)\b", "You accept a price before the work is clear.", "Give a price or a range with what it includes."),
    ("always there", r"\b24 ?[/x] ?7\b|\b(available|online) (any ?time|all the time|round the clock)\b", "You sleep, and a night message without an answer then looks like a broken promise.", "Name your hours: \"I answer within one working day\"."),
    ("very fast", r"\b(asap|as soon as possible|immediately|right away|in no time|super fast)\b(?=[^.\n]{0,40}\b(deliver|finish|complete|done|ready)\b)|\b(deliver|finish|complete|done|ready)\b[^.\n]{0,30}\b(asap|as soon as possible|in no time)\b", "No date is worse than a later date.", "Give a date or a number of weeks."),
    ("everything", r"\b(everything|anything|all features?) (you|the client) (want|need|wish|imagine|ask)s?\b|\bwhatever you (want|need)\b", "This takes in things that nobody has named yet.", "List what is included, and what is not."),
]

EMPTY = [
    ("Dear Sir/Madam", r"^\W*(dear|respected|hello|hi)? ?(sir|madam|sir ?/ ?madam|hiring (manager|team))\b"),
    ("I hope this message finds you well", r"\bhope (this|you)[^.\n]{0,30}(finds you|doing) ?(well|good|great)?"),
    ("I am the perfect fit", r"\b(perfect|ideal|best|right) (fit|candidate|match|person|choice)\b"),
    ("passionate", r"\bpassionate\b|\bdedicated (developer|professional|freelancer)\b|\bhard.?working\b"),
    ("expert", r"\b(rock ?star|ninja|guru|world.?class|top.?notch|best.in.class)\b"),
    ("high quality", r"\bhigh[- ]quality (work|code|results?|solutions?|apps?)\b|\bpixel[- ]perfect\b|\bquality work\b"),
    ("cutting-edge", r"\b(cutting[- ]edge|state[- ]of[- ]the[- ]art|seamless(ly)?|leverag(e|ing)|robust and scalable|game.?changer|synerg\w+)\b"),
    ("I read your job post", r"\bi(('ve| have)? (carefully |just )?(read|went through|gone through|reviewed)|'m| am) [^.\n]{0,25}\b(your )?(job (post|description|details)|requirements)\b(?!.{0,5}:)"),
    ("kindly", r"\bkindly\b|\bdo the needful\b"),
    ("let's discuss further", r"\blooking forward to (your|hearing|a positive|working)\b[^.\n]{0,30}[.!]?\s*$"),
]


def promises(text):
    """(name, words, why, better, position)"""
    out = []
    for name, pat, why, better in PROMISES:
        for m in re.finditer(pat, text, re.I):
            line = text[text.rfind("\n", 0, m.start()) + 1:m.start()]
            if re.search(r"\b(no|not|never|don'?t|cannot|can'?t|nobody|without|not included|excluded?)\b[^.]{0,30}$", line, re.I) or re.match(r"[^.,\n]{0,15}\b(not|never|impossible)\b", text[m.end():], re.I):
                continue
            out.append((name, m.group(0).strip(), why, better, m.start()))
            break
    return out


def empty_words(text):
    return [(n, m.group(0).strip()) for n, p in EMPTY for m in [re.search(p, text.strip(), re.I | re.M if n.startswith("let") else re.I)] if m]
