# Client Work

You are a freelancer. A client writes: *"I need a simple app. How much?"* Client Work helps you to answer: is this job **real**, what does it **really** take, what is a **fair price**, and what do you **write back**?

It is a skill for Claude. A script does the counting and the checking. Claude reads the post, thinks with you, and writes in your voice. You decide the price, and only you send.

The script also works without any AI. It is plain Python with nothing to install.

- Finds usual tricks and hidden work in a job post, and the questions that change the price
- Turns a list of work into a price, dates and payments that always add up
- Checks a proposal before you send it: wrong numbers, invented claims, dangerous promises, contact details that can cost your account
- Prices each new wish, and keeps the accepted quote untouched
- Keeps a diary and drafts the messages that nobody likes to write: late, unpaid, "that costs extra"
- Never sends anything, never uses the internet, never invents a number or a project

Made for apps, websites and software. The parts for proposals, messages and lists work for other jobs too.

## Contents

- [Example: a weak proposal](#example-a-weak-proposal)
- [Example: a price that adds up](#example-a-price-that-adds-up)
- [Example: "can you also do iPhone?"](#example-can-you-also-do-iphone)
- [Quick start](#quick-start)
- [Use it with Claude](#use-it-with-claude)
- [Use it without Claude](#use-it-without-claude)
- [What it checks](#what-it-checks)
- [Rules of platforms and countries](#rules-of-platforms-and-countries)
- [Privacy](#privacy)
- [Limits](#limits)
- [Tests and contributing](#tests-and-contributing)

All examples below are in the folder [`examples`](examples). The client is invented, and the output here is shortened.

## Example: a weak proposal

```text
$ python3 scripts/client.py check examples/proposal-weak.txt --brief examples/job.txt --quote examples/quote.json

  BLOCK P-02: Contact details: +44 7700 900123, WhatsApp. No contact details and no talk
     outside Upwork before the contract has started. It can cost the account.
  BLOCK P-04: "$900" is not in the quote. There the price is USD 1,155 to 1,705.
  BLOCK P-06: The client asked you to begin with "Lemon". Without it the answer is thrown
     away.
  FIX SOON P-08: It begins with you: "I am a passionate Android developer with 10+ years
     ...". The client sees this line first, next to many others that begin the same way.
     Do: Begin with their problem in one sentence, then what you would do first.
  FIX SOON P-11: "unlimited revisions": Nobody can price this. The work never ends.
     Do: Name a number: "two rounds of changes for each part".
  FIX SOON P-12: Claims without a proof in me.json: "10+ years of experience", "100+ apps".
     Do: Is it true today, and can you show it? Then write it into me.json. If not, take it
         out.
  ...
```

[`examples/proposal.txt`](examples/proposal.txt) is a better answer to the same post. It begins like this:

> Lemon. You lose bookings in the evening, when nobody answers the phone. So the first thing I would build is the booking itself: day, time, address, done.

## Example: a price that adds up

```text
$ python3 scripts/client.py quote examples/quote.json --brief examples/job.txt

  Price: USD 1,155 to 1,705
  You receive about USD 982 to 1,705 after the 0 to 15% fee of Upwork, before tax and bank
  costs.

  Payments
    1. Booking: USD 578 to 825, ready 17 to 20 January 2027
    2. Payment and reminders: USD 467 to 715, ready 27 January to 2 February 2027
    3. Live on Google Play: USD 110 to 165, ready 16 to 23 February 2027
    With 25 hours per week, and 5 days for the client to test each part, and 14 days of waiting.

Check
  FIX SOON Q-16: The price goes up to USD 1,705, and the client spoke of USD 1,500.
     Do: Say it openly. USD 1,500 pays 60 hours: offer the most useful part for that, and
         the rest later.
```

With `--page` it also writes a clean page for the client, without your hourly rate. Open it in the browser and print it as PDF.

## Example: "can you also do iPhone?"

```text
$ python3 scripts/client.py change examples/quote.json examples/change-ios.json

Change 1: The same app for iPhone
  Price: +USD 743 to 1,018
  Time:  +9 days to 12 days

  Accepted quote:      USD 1,155 to 1,705 (not changed)
  New total:           USD 1,898 to 2,723

  Not agreed yet. Send the price and the date, and wait for a written yes. Then run it
  again with --agreed.
```

(First run `python3 scripts/client.py accept examples/quote.json`. It means: the client said yes to this version.)

## Quick start

You need Python 3.9 or newer.

```bash
git clone https://github.com/rkshani/Client-Work.git client-work
cd client-work
python3 scripts/client.py brief examples/job.txt --on upwork
python3 scripts/client.py check examples/proposal-weak.txt --brief examples/job.txt --on upwork
```

On Windows, use `python` in place of `python3`.

For your own jobs, make a folder and tell it who you are. This is needed only once:

```bash
python3 scripts/client.py start ~/clients
```

Fill in `~/clients/me.json`: your services, currency, rate, hours per week, and `proof`. Proof is the list of things that are true and that you can show. The script warns you about each claim that is not in it.

## Use it with Claude

With Claude you get more than the script. Claude reads the whole post, sees a trick in new words, finds the problem behind the wish, and writes the proposal, the quote and the messages.

### Step 1: Install

**Claude Code, for all your projects**

```bash
git clone https://github.com/rkshani/Client-Work.git ~/.claude/skills/client-work
```

**Claude app (web or desktop)**

Make a zip, then upload it where you manage Skills in Claude's settings:

```bash
git clone https://github.com/rkshani/Client-Work.git client-work
cd client-work
git archive --format=zip --prefix=client-work/ -o client-work.zip HEAD
```

### Step 2: Ask

Paste the job post or the message of the client, and write in your own language, for example:

- "Is this job real? What should I ask?"
- "Write a proposal for this. My rate is 25 dollars, I need about 40 hours"
- "Make a quote with three payments"
- "The client wants iOS too. What do I say?"
- "The client has not paid for two weeks. Write a kind message"
- "Read this contract. What can go wrong for me?"
- "Find ten salons in Leeds whose app is old"

### Step 3: Decide

Claude asks for your hours and your rate. It does not choose them for you. Read the text once more, change what does not sound like you, and send it yourself.

## Use it without Claude

| Command | What it does |
|---|---|
| `start FOLDER` | Makes `me.json` and an empty list for businesses |
| `brief job.txt --on upwork --make quote.json` | Warning signs, hidden work, questions, and a quote file to fill in |
| `quote quote.json --brief job.txt --page` | Price, dates, payments, check, and the page for the client |
| `check proposal.txt --brief job.txt --quote quote.json` | Checks a text before you send it |
| `accept quote.json` | The client said yes. This version is fixed |
| `change quote.json change.json --agreed` | What a new wish costs. Without `--agreed` it only shows it |
| `log quote.json --done "..." --hours 5 --part 1` | Diary. `status quote.json` compares your hours with the plan |
| `message quote.json progress` | Draft of a message: kickoff, progress, waiting, late, newwish, handover, payment, followup, decline |
| `track add "Title" --on upwork --price 750` | List of all offers. `track` alone shows what was answered and won |
| `leads businesses.csv` | Joins doubles, asks for proof, ranks, and says if a cold e-mail is allowed |

Useful options of `check`: `--limit 1500` (most characters), `--old` (is it a copy of your other texts?), `--message` (a running project), `--mail --to GB` (a cold e-mail).

**Exit codes**: `0` fine, `2` a BLOCK or a missing fact, `3` the script could not run. More: [`references/files.md`](references/files.md). All fields of the quote file: [`references/quote.md`](references/quote.md).

## What it checks

**A job post.** 15 kinds of warning signs, for example: you must pay first, they want your account, you must run their code before the interview, work before pay, changes without an end. And 21 kinds of work that clients forget to name, such as refunds, deleting an account, the App Store review, or old code.

**A quote.** Is there time for testing and handover? Does work hide in a line of 60 hours? When is a part finished, and who can check it? Is everything paid at the end? Does it fit the date and the budget? Is something in the post but not in the quote? What do you earn per hour with this fixed price?

**A text.** Length, contact details, numbers and dates that differ from the quote, the code word, unanswered questions, the first sentence, ten kinds of dangerous promises, claims without proof, empty words, copied text, and places of a template that are still empty.

| Word | Meaning |
|---|---|
| **BLOCK** | Do not send it like this |
| **FIX SOON** | It will probably cost you time, money or the job |
| **GOOD TO KNOW** | Look at it, and decide |

What was not checked is always named.

## Rules of platforms and countries

[`scripts/rules.json`](scripts/rules.json) has the rules for Upwork, Fiverr, Airtasker and LinkedIn, and for cold e-mails to the United States, United Kingdom, Canada, Australia, Germany and Austria, with links. They were read on **23 December 2026**. Rules change: a pull request for this file helps everyone.

The script has no command to collect addresses or to send mails, and it will not get one. Ten businesses with a real reason to talk are better than 500 addresses.

## Privacy

- Everything stays on your computer. The script never uses the internet.
- Quotes, diaries and lists have names and prices of clients. Do not put your `clients` folder into a public repository.
- The page for the client shows no hourly rate and no safety, unless you ask for it.
- If you use it through Claude, Claude reads what you give it, as in any chat. Take out secrets of a client that are not needed.

## Limits

- **The warning signs are a list of words.** In a test with 15 invented bad sentences in unusual words, it found only 1. The list is longer now and finds 6 of them, but new tricks will have new words. Read the post yourself with the questions in [`references/brief.md`](references/brief.md), or let Claude do it.
- It was tested with invented posts and proposals, not with a large number of real ones. Did it miss something, or warn without a reason? Please open an issue with the sentence.
- It cannot know how long your work takes. Your hours are the only source. `status` shows after each job how far you were off.
- It cannot know if a claim is true, or if a client will pay.
- The texts and checks are for English. Claude can write in your language, but then many word checks find nothing.
- It gives no legal and no tax advice. For large sums or a contract of the client, ask a lawyer.

This project is not made or approved by Upwork, Fiverr, Airtasker, LinkedIn or Google.

## Tests and contributing

```bash
python3 tests/run_tests.py
```

The lists are simple files, and [`references/files.md`](references/files.md) shows how to add a warning sign, a dangerous promise or a country.

```text
SKILL.md        steps that Claude follows
scripts/        start with client.py; the lists are in the .json files
references/     guides: brief, quote, proposal, outreach, agreement, files
examples/       one invented client, from the job post to the change
tests/          self test
```

More skills for the same work: [security-auditor](https://github.com/rkshani/security-auditor) finds leaked keys and unsafe code, [Play Release](https://github.com/rkshani/Play-Release) checks an app before it goes to Google Play, and [Debug Doctor](https://github.com/rkshani/Debug-Auditor) finds the real cause of a crash.

## License

[MIT](LICENSE). You can use, change and share it, also in paid work. Keep the copyright line.

Made by [Shayan Gul](https://github.com/rkshani).
