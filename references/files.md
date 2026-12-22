# Files, exit codes and how to add something

## me.json

It stands in the folder of the job, or one or two folders above. So one file is enough for all clients.

| Field | Example |
|---|---|
| `name` | `"Sam"` |
| `services` | `["Android apps", "app rescue"]` |
| `currency`, `rate`, `hours_per_week` | `"USD"`, `25`, `25` |
| `platforms` | `["upwork", "direct"]` |
| `proof` | `[{"claim": "Booking app for a barber shop, 2025", "link": "https://..."}]` Only true things that you can show |
| `niches`, `countries` | `["salon", "clinic"]`, `["US", "GB"]` |
| `avoid` | Names, websites or words: `["casino", "oldclient.com"]` |

A good order of folders:

```text
clients/
  me.json
  cleaning-app/   job.txt  quote.json  proposal.txt  change-ios.json
  barber/         ...
```

## What the script writes

| File | From |
|---|---|
| `quote.html`, `quote.md` | `quote --page`: the page for the client |
| `LIST-short.csv` | `leads`: the clean list. Your list is not changed |
| `.client-work/QUOTE.json` | `accept`, `change --agreed`, `log`: the fixed quote, changes, diary |
| `.client-work/offers.json` | `track`: all offers |

These files have names and prices of clients. Do not put them into a public repository. `.client-work` has its own `.gitignore`.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | Done. There can be hints |
| 2 | A BLOCK, or something is missing that only the user knows |
| 3 | The script could not run: a file is missing, a wrong option |

## Add a warning word

All lists are JSON or short Python lists:

- `scripts/flags.json`: warning signs in a post. `"to_you": true` means that the sign counts only when it is about the freelancer, not about users of the app. `"on"` limits it to some platforms
- `scripts/hidden.json`: work that clients forget. `words` finds it in the brief, `find` looks if the quote has it
- `scripts/promises.py`: dangerous promises and empty words
- `scripts/rules.json`: platforms and countries, with links and the day

Add one sentence that must be found and one normal sentence that must not be found to `tests/run_tests.py`, then run it.
