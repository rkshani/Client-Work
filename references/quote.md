# Price, time and payments

## How to estimate

1. Cut the work into lines that a person can see and test. No line is longer than three days.
2. Give each line two numbers: if all goes well, and if the usual trouble comes. `[8, 14]`
3. Ask the user for the hours, or offer your own numbers and say that they are only a start. Only the user knows how fast the work goes. The hours of old projects are better than any feeling: `status` shows them.
4. Add what is always forgotten: testing, publishing, talking, changes, waiting for a store.
5. Add 10 to 20 percent `safety`. More if there is old code or a system that you do not know.

The rate is the choice of the user. Say what a rate means ("this pays 60 hours"), but do not tell anybody that a price is "the market price" without a source.

## Which kind of price

| `price` | Use it when | Risk is with |
|---|---|---|
| `"range"` | Something is still unsure. The normal case for a first offer | both |
| `"fixed"` | The scope is clear and written down. The script takes the higher number, or your `fixed_price` | you |
| `"hourly"` | Old code, search for a bug, care every month | the client |

Many platforms want one number. Then offer the range in the text, clear up the open question, and enter the final number after that.

Very unsure? Sell a small first step: "Five hours. I read the code, and you get a list of what is wrong and a price for each point. You can use it with any developer."

## The budget is too small

Do not lower the price for the same work. Take work out:

1. What must the first version have, so that one real person can use it?
2. Offer this part for the budget, and name the rest with its price ("later").
3. If even that does not fit, say it kindly and stop. `message QUOTE.json decline` has a draft.

## Payments

- On a platform: begin a part only when its money is in the deposit of the platform.
- Direct client: 20 to 40 percent before the start (`"deposit": 30`), then after each part.
- Each part ends with something the client can test. `done_when` is a sentence that both can check with yes or no.
- Accounts for store, server and payment belong to the client from the first day. Then nobody can hold the other one's app.

## After the delivery

"Support" without a limit is the most expensive word in a quote. Three different things:

| | What | Price |
|---|---|---|
| Mistakes | It does not work as written in the quote | included, for `support_days` |
| Care | New phone versions, library updates, looking after the server | a fixed amount per month, with a number of hours |
| Wishes | Something new | `change`, each time |

A client asks for "one year of maintenance"? Offer care by the month, with hours that do not add up, a time in which you answer, and an end for both sides (for example 30 days).

## The quote file

`brief JOB.txt --make quote.json` writes one with empty hours. All fields:

| Field | Meaning |
|---|---|
| `title`, `client`, `from`, `problem` | Texts for the page |
| `currency`, `rate`, `hours_per_week` | Taken from `me.json` when they are empty |
| `platform` | `upwork`, `fiverr`, `airtasker`, `direct`. Sets the fee |
| `fee` | Your real fee in percent, or two numbers. Upwork shows it before you send the offer |
| `price`, `fixed_price`, `round_to` | See above. `"round_to": 10` rounds to tens |
| `start`, `deadline`, `budget` | Dates like `2027-01-31` |
| `work` | Lines with `name`, `hours`, `milestone` (number of the part), `group`, `optional`, `text` |
| `group` | `design`, `build` (when empty), `test`, `handover`, `talk` |
| `safety` | Percent |
| `milestones` | Parts with `name`, `done_when`, `wait_days` (store review, closed test) |
| `extras` | `name`, `cost`, `per` ("year"), `paid_by` (`client` or `me`) |
| `not_included`, `client_gives`, `later`, `rules` | Lists of sentences. `rules` are added to "How we work" |
| `revisions`, `support_days`, `check_days`, `valid_days`, `deposit` | Numbers |
| `code_after_payment` | `true`: accounts belong to the client, and the code after the payment of each part |
| `away` | Holidays: `[["2027-03-10", "2027-03-14"]]` |
| `show_hours` | `true` shows hours on the page. The rate is shown only for hourly work |

## Changes

After `accept` the quote is fixed. A new wish gets its own file with `title`, `work`, `remove` (names of lines) and `extras`. `change` shows only the difference and the new total. The accepted quote stays the same, so that everybody can see later what was agreed when.
