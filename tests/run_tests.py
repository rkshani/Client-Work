#!/usr/bin/env python3
"""Self test. Works only with invented clients in a temp folder. Needs only Python."""
import contextlib, csv, io, json, re, shutil, sys, tempfile, unittest
from decimal import Decimal as D
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "scripts"))
import brief, client, common, leads, promises, proposal, quote  # noqa: E402

UP, AIR, FIV = (common.platform(x) for x in ("upwork", "airtasker", "fiverr"))
DAY = ["--today", "2026-12-23"]


def run(*args):
    """(exit code, everything that was printed)"""
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        try:
            code = client.main([str(a) for a in args])
        except SystemExit as e:
            code = e.code
    return code, out.getvalue()


def job(**more):
    q = {"title": "Tool", "currency": "USD", "rate": 25, "hours_per_week": 25, "work": [{"name": "Building", "hours": 24}, {"name": "Testing", "group": "test", "hours": 6}]}
    q.update(more)
    return q


def codes(f):
    return {x["code"] for x in f.list}


class Folder(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir, True)

    def put(self, name, data):
        return common.save(self.dir / name, data)

    def example(self):
        shutil.copytree(ROOT / "examples", self.dir / "x")
        return self.dir / "x"


# ------------------------------------------------------------------ brief
SIGNS = {  # one sentence that must be found, one normal sentence that must not
    "You must pay to get the work": ("Please pay a registration fee of 20 USD first.", "Users pay a registration fee in the app."),
    "Money that goes through you": ("You will receive payments on our behalf.", "Users can receive payments from other users."),
    "They want your account or your name": ("We want to rent your Upwork account.", "You get access to our Play Console account."),
    "Remote control of your computer": ("We install AnyDesk on your laptop.", "This is a remote job, you use your own computer."),
    "You must run their code before you are hired": ("Before the interview please clone the repository and run the project.", "After the contract starts we give you access to the repository."),
    "The work itself is not allowed": ("I need 200 five star reviews.", "Customers rate the driver with one to five stars."),
    "Talk or payment outside the platform": ("Contact me on Telegram.", "Please no Telegram messages, only the chat here."),
    "Work before the pay": ("Please make the first page for free.", "The app offers a free trial of 7 days."),
    "Pay with hope": ("We offer revenue share only.", "Show the profit of the month on a chart."),
    "Changes without an end": ("Unlimited revisions until I am happy.", "We offer support for 12 languages."),
    "A large product in one short word": ("Just a simple app like Uber.", "Users sign in with Facebook or e-mail."),
    "Copy of another product": ("I want an exact copy of the Calm app.", "The admin can duplicate a product."),
    "Very urgent": ("We need it ASAP.", "Users see the news of today."),
    "Somebody was here before": ("Our previous developer left.", "The old developer account must move to the company."),
    "Cheap now, more later": ("More work after this if it goes well.", "We want a long-term partner."),
}


class Brief(Folder):
    def test_every_sign(self):
        self.assertEqual({f["name"] for f in brief.FLAGS}, set(SIGNS))
        for name, (bad, good) in SIGNS.items():
            self.assertIn(name, [f["name"] for f in brief.flags(bad, "upwork")], bad)
            self.assertEqual([], [f["name"] for f in brief.flags(good, "upwork")], good)

    def test_chat_apps_are_fine_with_a_direct_client(self):
        self.assertEqual([], brief.flags("Contact me on Telegram.", "direct"))

    def test_money(self):
        def first(t):
            return brief.amounts(t)[0][:4]
        self.assertEqual(first("Budget: $5-10k"), ("USD", 5000, 10000, False))
        self.assertEqual(first("Budget is $500-1k fixed"), ("USD", 500, 1000, False))
        self.assertEqual(first("I pay 15 USD per hour"), ("USD", 15, 15, True))
        self.assertEqual(first("Rs 50,000 for all"), ("PKR", 50000, 50000, False))
        self.assertEqual(first("about 1.200 people, 300 EUR"), ("EUR", 300, 300, False))
        self.assertEqual([], brief.amounts("Android 15, 3 screens, 40 people, 2 weeks"))

    def test_code_words(self):
        for t, want in (('Please start your proposal with the word "Lemon" so I know.', ("Lemon", None)), ("Begin your reply with 'I read it'.", ("I read it", None)), ('Include the word "blue" in your answer.', (None, "blue")),
                        ('Start with the "Home" screen.', (None, None)), ("We start in January with the app.", (None, None))):
            self.assertEqual(brief.orders(t), want, t)

    def test_hidden_work_and_no(self):
        self.assertIn("payments", [h["key"] for h in brief.hidden("Customers pay with card")])
        self.assertNotIn("ios", [h["key"] for h in brief.hidden("Android only, no iOS for now")])
        self.assertEqual({"design", "handover", "test"} & {w["group"] for w in brief.skeleton(brief.look("Design an app and publish it on the Play Store", None, {}), "x", {}, None)["work"]}, {"design", "handover", "test"})

    def test_nothing_is_guessed(self):
        self.put("job.txt", "an app")
        self.assertEqual(run("brief", self.dir / "job.txt")[0], 2)
        x = self.example()
        code, out = run("brief", x / "job.txt", "--make", x / "new.json")
        self.assertEqual(code, 0)
        self.assertIn("begin your answer with \"Lemon\"", out)
        self.assertIn("60 hours", out)
        self.assertTrue(all(w["hours"] is None for w in json.loads((x / "new.json").read_text("utf-8"))["work"]))
        code, out = run("quote", x / "new.json")
        self.assertEqual(code, 2)
        self.assertIn("Nothing was invented", out)
        self.assertEqual(run("brief", x / "job.txt", "--make", x / "new.json")[0], 3)


# ------------------------------------------------------------------ quote
class Quote(Folder):
    def test_testing_belongs_to_the_price(self):
        r = quote.compute(job(extras=[{"name": "Store", "cost": 25, "paid_by": "client"}]))
        self.assertEqual((r["hi"], r["total"]), (30, (750, 750)))
        r = quote.compute(job(work=[{"name": "Building", "hours": 24}]))
        f = quote.check(job(work=[{"name": "Building", "hours": 24}]), r)
        self.assertIn("6 hours", next(x["fix"] for x in f.list if x["code"] == "Q-02"))
        self.assertEqual(f.worst(), 0)

    def test_parts_always_add_up(self):
        for rate in (7, 25, 33.33, 41.5):
            for step in (1, 5, 50, 0.01):
                for dep in (0, 30, 33.3):
                    for kind in ("range", "fixed", "hourly"):
                        q = job(rate=rate, round_to=step, deposit=dep, price=kind, safety=12.5, milestones=[{"name": n} for n in "abc"],
                                work=[{"name": "a", "hours": [3, 7]}, {"name": "b", "hours": [1.5, 11], "milestone": 2}, {"name": "c", "hours": 5, "milestone": 3, "group": "test"}])
                        r = quote.compute(q)
                        for k in (0, 1):
                            self.assertEqual(r["deposit"][k] + sum(s["pay"][k] for s in r["stones"]), r["total"][k], (rate, step, dep, kind))

    def test_optional_and_fixed(self):
        q = job(price="fixed", fixed_price=500)
        q["work"].append({"name": "Extra", "hours": 100, "optional": True})
        r = quote.compute(q)
        self.assertEqual((r["total"], r["high"]), ((500, 500), 750))
        f = quote.check(q, r)
        self.assertIn("USD 16.67 per hour", next(x["text"] for x in f.list if x["code"] == "Q-07"))
        self.assertEqual(f.worst(), 0)

    def test_calendar(self):
        q = job(start="2027-01-04", check_days=3, milestones=[{"name": "a"}, {"name": "b", "wait_days": 14}], work=[{"name": "a", "hours": 25}, {"name": "b", "group": "test", "hours": 25, "milestone": 2}])
        r = quote.compute(q)
        self.assertEqual([s["days"][1] for s in r["stones"]], [7, 14 + 3 + 14])
        self.assertEqual(str(r["stones"][0]["ready"][1]), "2027-01-10")
        q["away"] = [["2027-01-05", "2027-01-06"]]
        self.assertEqual(str(quote.compute(q)["stones"][0]["ready"][1]), "2027-01-12")
        q["deadline"] = "2027-01-20"
        self.assertIn("Q-15", codes(quote.check(q, quote.compute(q))))

    def test_fee(self):
        self.assertEqual(quote.compute(job(platform="fiverr"))["fee"], [20, 20])
        self.assertEqual(quote.compute(job(platform="upwork", fee=10))["fee"], [10, 10])
        self.assertIsNone(quote.compute(job(platform="airtasker"))["fee"])

    def test_bad_input(self):
        for bad in ({"rate": 0}, {"rate": -5}, {"rate": "abc"}, {"rate": True}, {"price": "cheap"}, {"deposit": 100}, {"start": "tomorrow"}, {"platform": "nowhere"}, {"work": [{"name": "x", "hours": [9, 3]}]}, {"work": [{"name": "x", "hours": "NaN"}]},
                    {"work": [{"hours": 3}]}, {"work": [{"name": "x", "hours": 3, "group": "magic"}]}, {"work": [{"name": "x", "hours": 3, "optional": True}]},
                    {"work": "x"}, {"work": [3]}, {"work": [{"name": "x", "hours": 3, "milestone": 1e30}]}, {"hours_per_week": 0.001}, {"extras": 3}, {"milestones": ["a"]}, {"away": [["x"]]}, {"fee": "?"}, {"not_included": {"a": 1}}):
            self.put("q.json", job(**bad))
            code, out = run("quote", self.dir / "q.json")
            self.assertIn(code, (2, 3), bad)
            self.assertNotIn("Traceback", out)
        self.put("q.json", "{ not json")
        self.assertEqual(run("quote", self.dir / "q.json")[0], 3)

    def test_the_brief_is_covered(self):
        q = job(not_included=["An app for iPhone"])
        text = next(x["text"] for x in quote.check(q, quote.compute(q), "Android and iOS app, customers pay with card").list if x["code"] == "Q-18")
        self.assertIn("Payments", text)
        self.assertNotIn("iOS", text)

    def test_the_page_hides_the_rate(self):
        x = self.example()
        q = json.loads((x / "quote.json").read_text("utf-8"))
        q["client"] = "Lee <script>alert(1)</script>"
        self.put("x/quote.json", q)
        code, out = run("quote", x / "quote.json", "--page")
        self.assertEqual(code, 0, out)
        page, md = (x / "quote.html").read_text("utf-8"), (x / "quote.md").read_text("utf-8")
        for t in (page, md):
            self.assertNotIn("per hour", t)
            self.assertNotIn("USD 25 ", t)
            self.assertNotIn("Safety", t)
            self.assertIn("USD 1,155 to 1,705", t)
        self.assertNotIn("<script>", page)
        q["work"] = [w for w in q["work"] if w.get("group") != "test"]
        self.put("x/quote.json", q)
        (x / "quote.html").unlink()
        self.assertEqual(run("quote", x / "quote.json", "--page")[0], 2)
        self.assertFalse((x / "quote.html").exists())


class Changes(Folder):
    def test_the_accepted_quote_stays(self):
        x = self.example()
        q, c = x / "quote.json", x / "change-ios.json"
        self.assertEqual(run("change", q, c)[0], 3)
        self.assertEqual(run("accept", q, *DAY)[0], 0)
        self.assertIn("Nothing was changed", run("accept", q)[1])
        code, out = run("change", q, c)
        self.assertIn("+USD 743 to 1,018", out)
        self.assertIn("USD 1,155 to 1,705 (not changed)", out)
        self.assertIn("USD 1,898 to 2,723", out)
        book = x / ".client-work/quote.json"
        before = json.loads(book.read_text("utf-8"))["quote"]
        run("change", q, c, "--agreed")
        self.assertIn("Nothing was added", run("change", q, c, "--agreed")[1])
        data = json.loads(book.read_text("utf-8"))
        self.assertEqual((len(data["changes"]), data["quote"]), (1, before))
        self.put("less.json", {"title": "No reminders", "remove": ["Reminder on the day before the visit"]})
        self.assertIn("-USD 83 to 110", run("change", q, self.dir / "less.json")[1])
        self.put("wrong.json", {"title": "x", "remove": ["Something else"]})
        self.assertEqual(run("change", q, self.dir / "wrong.json")[0], 3)
        other = json.loads(q.read_text("utf-8"))
        other["work"][0]["hours"] = [1, 2]
        q.write_text(json.dumps(other), "utf-8")
        code, out = run("quote", q)
        self.assertEqual(code, 2)
        self.assertIn("Q-00", out)
        self.assertEqual(run("accept", q)[0], 3)

    def test_a_new_rate_changes_only_new_quotes(self):
        x = self.example()
        me, q = json.loads((x / "me.json").read_text("utf-8")), json.loads((x / "quote.json").read_text("utf-8"))
        q["rate"] = None
        self.put("x/quote.json", q)
        run("accept", x / "quote.json")
        self.put("x/me.json", dict(me, rate=40, name="Kim"))
        code, out = run("quote", x / "quote.json")
        self.assertEqual(code, 0, out)
        self.assertIn("USD 1,155 to 1,705", out)

    def test_diary_and_messages(self):
        x = self.example()
        q = x / "quote.json"
        run("accept", q, *DAY)
        self.assertIn("Written down", run("log", q, "--done", "Booking works", "--hours", "40", "--part", "1", *DAY)[1])
        self.assertIn("Nothing was added", run("log", q, "--done", "Booking works", "--hours", "40", "--part", "1", *DAY)[1])
        self.assertEqual(run("log", q)[0], 3)
        self.assertEqual(run("log", q, "--done", "x", "--part", "9")[0], 3)
        self.assertIn("OVER by 7", run("status", q)[1])
        code, out = run("message", q, "progress", "--sent")
        self.assertIn("- Booking works", out)
        self.assertEqual(run("message", q, "progress")[0], 3)
        for kind in client.talk.KINDS:
            if kind != "progress":
                code, out = run("message", q, kind, "--part", "1")
                self.assertEqual(code, 0, kind)
                self.assertTrue(out.startswith("Hello Lee,\n\n"), out)
                self.assertRegex(out.split("\n")[2], r"^[A-Z\"\[]")
        self.put("x/m.txt", run("message", q, "late", "--part", "1")[1].split("-- ")[0])
        code, out = run("check", x / "m.txt", "--message")
        self.assertEqual(code, 2)
        self.assertIn("[new date]", out)


# ------------------------------------------------------------------ texts
class Checks(Folder):
    def test_examples(self):
        x = self.example()
        code, out = run("check", x / "proposal.txt", "--brief", x / "job.txt", "--quote", x / "quote.json", "--on", "upwork")
        self.assertEqual(code, 0, out)
        self.assertIn("Nothing to repair", out)
        code, out = run("check", x / "proposal-weak.txt", "--brief", x / "job.txt", "--quote", x / "quote.json")
        self.assertEqual(code, 2)
        for c in ("P-02", "P-04", "P-06", "P-07", "P-08", "P-10", "P-11", "P-12", "P-13"):
            self.assertIn(c, out)

    def test_contact(self):
        def f(t, on):
            return [x["level"] for x in proposal.check(t, on).list if x["code"] == "P-02"]
        for t in ("Write to sam@example.com", "sam (at) example (dot) com", "+44 7700 900123", "0300 1234567", "Reach me on WhatsApp"):
            self.assertEqual(f(t, UP), ["BLOCK"], t)
        for t in ("I use Room 2.8.4 and Kotlin 2.2.20", "Ready on 2027-01-20", "The app sends a WhatsApp message to the customer", "1,155 to 1,705", "Android 12 to 16"):
            self.assertEqual(f(t, UP), [], t)
        self.assertEqual(f("See www.example.com", AIR), ["BLOCK"])
        self.assertEqual(f("See www.example.com", UP), ["GOOD TO KNOW"])
        self.assertEqual(f("play.google.com/store/apps/details?id=a.b", UP), [])
        self.assertEqual(f("Write to sam@example.com", common.platform("direct")), [])

    def test_limits(self):
        self.assertIn("P-01", codes(proposal.check("a" * 1501, AIR)))
        self.assertNotIn("P-01", codes(proposal.check("a" * 1500, AIR)))
        self.assertIn("P-01", codes(proposal.check("a" * 201, common.platform("linkedin"))))
        self.assertIn("P-05", codes(proposal.check("I can do it for 20 USD per hour.", AIR)))

    def test_every_promise(self):
        bad = ["unlimited revisions", "I work until you are satisfied", "lifetime support", "one year free maintenance", "a bug-free app", "I guarantee approval in the store", "within your budget", "available 24/7", "I will deliver it asap", "I do everything you want"]
        good = "Unlimited revisions are not included. I cannot promise a bug-free app. For 30 days I repair mistakes. The app shows the approval of the manager. You see everything on one screen."
        for t, p in zip(bad, promises.PROMISES):
            self.assertTrue(promises.promises(t), (p[0], t))
        self.assertEqual([], promises.promises(good))

    def test_claims_need_a_proof(self):
        def f(t, me=None):
            return "P-12" in codes(proposal.check(t, UP, me=me or {}))
        self.assertTrue(f("I have 7+ years of experience."))
        self.assertTrue(f("I am Top Rated."))
        self.assertTrue(f("I built a chat app for a hospital."))
        me = {"proof": [{"claim": "Chat app for a hospital, 7 years of Android work, Top Rated"}]}
        for t in ("I have 7+ years of experience.", "I am Top Rated.", "I built a chat app for a hospital."):
            self.assertFalse(f(t, me), t)
        self.assertFalse(f("It is ready in 5 to 7 weeks and works on Android 12 to 16."))

    def test_copied_text(self):
        x = self.example()
        shutil.copy(x / "proposal.txt", x / "older.txt")
        self.assertIn("P-16", run("check", x / "proposal.txt", "--brief", x / "job.txt", "--old")[1])

    def test_mail(self):
        text = "Subject: Your app closes on Android 15\n\nHello Anna, your salon app closes at the start. Is somebody working on it?\n\nSam, 12 Example Street, Leeds. If this is not for you, answer stop."
        self.assertNotEqual(proposal.check(text, country="US", kind="mail").worst(), 0)
        self.assertEqual(proposal.check(text, country="DE", kind="mail").worst(), 0)
        self.assertEqual(proposal.check(text.replace("answer stop", "sorry"), country="GB", kind="mail").worst(), 0)
        self.assertEqual(proposal.check(text.replace("12 Example Street, ", ""), country="US", kind="mail").worst(), 0)
        self.assertEqual(proposal.check(text.replace("Subject: ", "Subject: Re: "), country="US", kind="mail").worst(), 0)
        self.assertIn("not known", proposal.check(text, kind="mail").list[0]["text"])


# ------------------------------------------------------------------ businesses and offers
class Leads(Folder):
    def test_example(self):
        x = self.example()
        code, out = run("leads", x / "businesses.csv", *DAY)
        self.assertEqual(code, 0, out)
        first = (x / "businesses-short.csv").read_text("utf-8")
        rows = {r["name"]: r for r in csv.DictReader(io.StringIO(first))}
        self.assertEqual(len(rows), 6)
        self.assertEqual(rows["Bright Homes Cleaning Ltd"]["places"], "3")
        self.assertEqual(rows["South Repair Shop"]["state"], "look first")
        self.assertEqual(rows["Quick Fix Repair LLC"]["proof"], "1")
        self.assertEqual((rows["Old Town Barber"]["state"], rows["Old Town Barber"]["rank"]), ("not ranked", ""))
        self.assertIn("ask first", rows["Anna's Salon"]["contact_rule"])
        self.assertNotIn("BigClean", first)
        run("leads", x / "businesses.csv", *DAY)
        self.assertEqual(first, (x / "businesses-short.csv").read_text("utf-8"))

    def test_without_a_profile(self):
        self.put("b.csv", "name\nA\n")
        code, out = run("leads", self.dir / "b.csv")
        self.assertEqual(code, 2)
        self.assertIn("Nothing was invented", out)

    def test_domains(self):
        for url, want in (("https://www.shop.co.uk/x?y", "shop.co.uk"), ("m.shop.com", "shop.com"), ("facebook.com/shop", ""), ("shop.wixsite.com", ""), ("relax.com", "relax.com"), ("n/a", ""), ("", "")):
            self.assertEqual(leads.domain(url), want, url)

    def test_other_files(self):
        self.put("me.json", {"services": ["apps"]})
        (self.dir / "b.csv").write_bytes("Company;Website;Problem\n=1+1;a.example;x\nCafé;b.example;y\n".encode("cp1252"))
        code, out = run("leads", self.dir / "b.csv")
        self.assertEqual(code, 0, out)
        t = (self.dir / "b-short.csv").read_text("utf-8")
        self.assertIn("Café", t)
        self.assertIn("'=1+1", t)

    def test_offers(self):
        f = ["--folder", self.dir]
        code, out = run("track", "add", "Booking app", "--on", "upwork", "--price", "750", "--currency", "USD", "--date", "2026-12-01", *f)
        i = re.search(r"\[(\w+)\]", out).group(1)
        self.assertIn("Nothing was added", run("track", "add", "Booking app", "--on", "upwork", *f)[1])
        self.assertIn("mark as silent", run("track", *f, *DAY)[1])
        run("track", i, "answered", *f, *DAY)
        run("track", i, "won", *f, *DAY)
        out = run("track", *f, *DAY)[1]
        self.assertIn("1 (100%)", out)
        self.assertIn("too few", out)
        self.assertEqual(run("track", "nope", "won", *f)[0], 3)


# ------------------------------------------------------------------ the skill itself
class Texts(unittest.TestCase):
    DOCS = [ROOT / "SKILL.md", ROOT / "README.md", *sorted((ROOT / "references").glob("*.md"))]

    def test_skill_file(self):
        t = (ROOT / "SKILL.md").read_text("utf-8")
        d = re.search(r"(?m)^description: (.*)$", t).group(1)
        self.assertLessEqual(len(d), 1024)
        self.assertNotRegex(d, r"[<>]")

    def test_links_and_commands(self):
        known = set(re.findall(r'cmd\("(\w+)"', (ROOT / "scripts/client.py").read_text("utf-8")))
        for f in self.DOCS:
            t = f.read_text("utf-8")
            for p in re.findall(r"`((?:references|scripts|tests|examples)/[\w./-]+)`", t) + ([] if f.name != "README.md" else re.findall(r"\]\((?!http|#)([^)]+)\)", t)):
                self.assertTrue((ROOT / p).exists(), f"{f.name}: {p}")
            for c in re.findall(r"client\.py (\w+)", t):
                self.assertIn(c, known, f.name)

    def test_the_readme_is_true(self):
        t = (ROOT / "README.md").read_text("utf-8")
        self.assertEqual((len(brief.FLAGS), len(brief.HIDDEN), len(promises.PROMISES)), (15, 21, 10))
        self.assertIn("15 kinds of warning signs", t)
        self.assertIn("21 kinds of work", t)
        self.assertIn("ten kinds of dangerous promises", t)
        self.assertIn("**" + common.nice(common.day(common.RULES["checked"], "checked")) + "**", t)
        with tempfile.TemporaryDirectory() as d:
            x = Path(d, "examples")
            shutil.copytree(ROOT / "examples", x)
            run("accept", x / "quote.json")
            for block in re.findall(r"```text\n\$ python3 scripts/client\.py (.*?)\n(.*?)```", t, re.S):
                out = run(*[a.replace("examples/", str(x) + "/") for a in block[0].split()])[1]
                for line in block[1].splitlines():
                    if line.strip() not in ("", "..."):
                        self.assertIn(line, out)

    def test_fields_are_explained(self):
        t = (ROOT / "references/quote.md").read_text("utf-8")
        for k in quote.KEYS:
            self.assertRegex(t, rf"`\"?{k}\b", k)

    def test_lists(self):
        for h in brief.HIDDEN:
            self.assertTrue(re.compile(h["words"], re.I) and re.compile(h["find"], re.I) and h["ask"].endswith("?") and h["work"], h["key"])
        for p in common.RULES["platforms"].values():
            self.assertTrue(p["pages"] or p["name"] == "Direct client")
        self.assertRegex(common.RULES["checked"], r"^\d{4}-\d\d-\d\d$")
        self.assertEqual(D("750"), quote.compute(job())["total"][0])


if __name__ == "__main__":
    unittest.main(verbosity=1)
