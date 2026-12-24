# Market research

Research answers a question a decision depends on. It is evidence the user can check, not an opinion. Use the `wolfpack:scout` agent when available (it writes `.wolfpack/research/<topic>.md`); otherwise research yourself with web search and write the same file.

## Method

1. **Frame.** Write the question and the decision it serves ("Is there a free app that already reminds people to water plants on iOS and Android? Decides Go / Go with changes"). Take users, platforms and markets from the brief or the discovery answers.
2. **Map competitors**, three kinds:
   - direct: same job, same platform;
   - indirect: same job, another way (a general to-do app, a calendar);
   - substitutes: what people do today instead, including nothing.
   Search each target platform's store, the web, and "alternative to <known product>" discussions. Mark the 3–6 that matter most.
3. **Profile** the important ones in the competitor table (below).
4. **Voice of the user.** Read real users, not marketing: recent store reviews and the 1–3 star ones per platform and country; communities (Reddit, forums, Hacker News, the product's own support forum or issue tracker); feature requests and "why I left" posts. Group what you read into themes; count mentions and independent sources per theme.
5. **Grade each theme:** strong = repeated by many users in two or more independent sources; medium = repeated in one source; anecdote = one or two voices.
6. **Synthesize:** table stakes (what every product in the space has), gaps (wanted and badly served), threats (strong incumbents, the platform owner itself, legal pressure), and what this means for the MVP, each linked to its evidence.
7. **Disconfirm.** Search for evidence against the idea as hard as for evidence for it.

## Competitor table

| Product | Kind | Platforms | Price / model | Rating (store, country, count, date) | Last update | Praised for | Complained about | Source |
|---|---|---|---|---|---|---|---|---|

Ratings always carry the store, the country, the review count and the date read; a rating alone means little.

## Citing

- Every fact has its URL and the date you read it: `([source](https://…), read 2026-12-16)`.
- Quotes: one short sentence at most, with its URL. Summarise the rest in your own words.
- Prices, ratings, store rules and laws change: they are true only as of their date.

## Every research file ends with

- **Answer:** the answer to the framed question, in two or three sentences, with its confidence.
- **Sources searched:** where you looked, what you searched for, and roughly how much you read. Research nobody can repeat is an opinion.
- **Limits:** what you could not reach (login walls, paywalls, bot blocks, regions) and what that may hide.

## Rules

- Public pages only. No logins, no paywall or bot-block bypass.
- Absence is not opportunity: an empty market may mean no demand. Say which you think it is, and why.
- Popularity is not quality.
- Research older than six months is out of date until re-checked.
- Market facts used in the brief link to the research file they came from.
