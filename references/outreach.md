# Find businesses and write to them

Ten businesses with a real reason to talk are better than 500 addresses.

## 1. Who

`start FOLDER` makes `me.json`. Without `services`, `countries` and `niches` the search has no aim, so ask for these three first. `avoid` has businesses, websites and words that must never be on the list: old clients, competitors of a client, things the user does not want to work for.

## 2. Look for a reason, not for an address

Something that you can see in public, and that one service of the user would solve:

| Where | What you can see |
|---|---|
| Google Play | Last update years ago, newer phones "not compatible", new reviews about crashes, no answers from the developer |
| Their website | "Call us to book", forms to print, no prices, a broken page on the phone |
| Reviews of the business | "Nobody answers the phone", "the order was lost" |
| Job pages | They look for a person to type data by hand |
| Agencies | Their list of services has apps, their team page has no app developer |

Write each one into `businesses.csv` with `seen` (what exactly), `source` (the link) and `date`. Two rules:

- **What you saw is not what you think.** "Last update in 2021" is seen. "They lose customers" is a guess, and belongs into a question.
- **Nothing about their money, their private life or single employees.** Only public pages of businesses, opened one by one. No collecting programs, no bought lists, no private phone numbers. This is not a tool to find out things about a person.

## 3. Give points

0, 1 or 2 for `fit` (does one service solve what you saw?) and `able` (can the user do it now, with the time there is?). The script gives the points for the proof: 2 for seen in the last 90 days with link and date, 1 for older. A line without proof gets no place on the list. A 0 for fit or able takes it out.

```bash
python3 scripts/client.py leads businesses.csv
```

It joins doubles, keeps two businesses with the same website apart until you know the owner, and says for each country if a cold e-mail is allowed. Then open the first five by hand again before anybody writes to them.

## 4. May I write to them?

| Country | Cold e-mail to a business |
|---|---|
| United States | Yes, with an honest subject, a postal address and a way to say stop |
| United Kingdom | Yes to companies (Ltd, LLP). Not to sole traders without their yes |
| Canada | Only when they published the address themselves, and the message fits the job of that person |
| Australia | Not without a yes. An address on a website alone is not enough |
| Germany, Austria | Not without a yes, also not to businesses |

The links are in `scripts/rules.json`. This is a short version and no legal advice. For every other country look it up first; in much of Europe the answer is no.

No e-mail allowed? These ways are open: answer their public job post, a letter by post, a talk at an event, a person who knows both, or good posts in the places where they read.

## 5. The first message

Five or six sentences. One business, one message, written for it:

> Subject: Your app does not open on Android 15
>
> Hello Anna,
>
> I looked at your salon app in Google Play. Three reviews since October say that it closes at the start on new phones. I tried it on a Pixel with Android 15 and saw the same.
>
> I am an Android developer and repair apps like this. I can tell you in two days what is wrong and what it costs.
>
> Is somebody working on it already?
>
> Sam, 12 Example Street, Leeds. If this is not for you, answer "stop", and I will not write again.

- Say only what you really did. "I tried it" must be true.
- One question that is easy to answer, also with no.
- One more message after a week, with something new in it. Then never again.
- "Stop" goes into `avoid` on the same day.
- Ten a day by hand. The same text to hundreds is spam, and the script has no command for it.

```bash
python3 scripts/client.py check mail.txt --mail --to GB
```
