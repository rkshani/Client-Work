# Proposals and messages

## What a proposal needs

A client reads many offers in a few minutes. Most begin with "I am a developer with X years". So:

1. **Their problem, in one or two sentences.** With one thing that stands only in this post.
2. **What you would do first**, and why this first.
3. **One proof.** One finished project that is like this one, with what it does. One is stronger than ten names.
4. **The plan** in two to four short points.
5. **Price and time**, from the quote.
6. **One question** that is easy to answer and shows that you thought about it.

100 to 200 words are enough. Airtasker allows 1,500 characters. Short sentences, no headings, no bold text.

**True or not at all.** Take experience only from `proof` in `me.json`, or from what the user said in this chat. If there is no fitting project, say what is close to it, or offer a small first part in place of a proof: "I have not built one with this payment company. That is why part 1 is only the payment, for USD 200, so that you see it work first." Never invent a client, a number, a review or a result.

### Example

> You lose bookings in the evening, when nobody answers the phone. So the first thing I would build is the booking itself: day, time, address, done. Large text, one question on each screen, so that older customers can use it alone.
>
> I built a booking app for a barber shop. Two people cannot take the same time there, and the owner gets a message for each new visit. You need the same.

`examples/` has the complete text and a weak one.

### Rules of the platforms

`scripts/rules.json` has them with links and the day they were read. In short: no contact details before the contract (Upwork, Airtasker) or at all (Fiverr); Airtasker wants the full price in the offer; a free LinkedIn invitation has 200 characters. More than 90 days since that day? Open the page again, or say how old the rule is.

## Messages in a project

| | When | The heart of it |
|---|---|---|
| `kickoff` | After the yes | What is finished when, what you need, how often you write |
| `progress` | Every week, also when little happened | Done, next, needed. Three lines are enough |
| `waiting` | The client is late | What stands still because of it, and from which day |
| `late` | You are late | The new date first, then the reason. Before the old date, not after it |
| `newwish` | "Can you also ..." | "Good idea", the price, and a choice |
| `handover` | A part is ready | How to test it, what is not solved yet |
| `payment` | The money is late | Ask if something is missing, name a day, stop the next part |
| `followup` | No answer to an offer | One new idea, not "just checking in". Once only |
| `decline` | You say no | The true reason, and a tip |

The script fills in only what is in the quote and the diary. Empty places stay in brackets, and `check --message` stops you when one is left. Then make the text sound like the user: the same words, length and language.

## Hard talks

- **"Can you do it cheaper?"** "Yes, with less in it. Without the admin panel it is USD 900. Would that work for the first version?"
- **"Another one does it for half."** "That can be right for you. What I include and they may not: tests on real phones, publishing, 30 days of repairs. Ask them for these three."
- **"It is only a small change."** "It may be small. I look at it and send you the price today."
- **"You promised that."** Look at the quote and the diary together. If it is in there, do it without a discussion. If not, show the sentence, kindly, and use `newwish`.
- **You made a mistake.** Say it first, before they find it: what happened, what it means for them, what you do until when.
- **A bad review is coming.** Solve the problem first. Do not offer money for a better review; the platforms forbid it.

The script never sends anything, and neither do you without a clear yes to this exact text.
