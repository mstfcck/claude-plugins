# Laws to check

A starting list of names to research, not a list of what applies, and not legal advice. Laws, thresholds, deadlines and fines change: never state them from memory. The research finds each one's current text and the regulator's guidance, with URL and date.

## Starting list per market

| Market or case | Names to research | Where to look first |
|---|---|---|
| EU and EEA | GDPR; the ePrivacy rules for cookies, trackers and marketing (national laws implement them); the EU AI Act when AI makes decisions about people | EUR-Lex (eur-lex.europa.eu), the European Data Protection Board (edpb.europa.eu), the national authority of each country |
| United Kingdom | UK GDPR, Data Protection Act 2018, PECR | legislation.gov.uk, the ICO (ico.org.uk) |
| Türkiye | KVKK (Law No. 6698) and the Board's decisions and secondary regulations | kvkk.gov.tr, mevzuat.gov.tr |
| United States | state privacy laws (California CCPA as amended by CPRA, and others that keep being added); COPPA for children under 13; HIPAA only for health data held for covered entities; sector rules (GLBA for finance) | the state attorney general or privacy agency (cppa.ca.gov for California), ftc.gov |
| Brazil | LGPD | the ANPD (gov.br/anpd) |
| Canada | PIPEDA and provincial laws (Québec Law 25 and others) | priv.gc.ca, the provincial commissioners |
| Other markets | the national data protection law and any data localisation rule | the national regulator; the IAPP's global legislation tracker as a pointer, not a source |
| App stores | Apple's privacy nutrition labels and App Tracking Transparency; Google Play's Data safety form | developer.apple.com, support.google.com/googleplay/android-developer |
| Any market | children's data, health and biometrics, payments, marketing e-mail and SMS, data that must stay in the country | the regulator of that sector |

## Questions the research answers per law

1. Does it apply to this product? (Where users are, company size or revenue thresholds, number of people, type of data.)
2. Which legal bases or grounds does it allow, and what are the conditions for consent?
3. Which rights do people have, and the deadline to answer a request?
4. Children: the age threshold and what is needed below it (parental consent, no profiling, design codes).
5. Cookies and trackers: opt-in or opt-out, and what counts as strictly necessary.
6. Transfers abroad: what mechanism is needed, and to which countries.
7. Registration duties: does the business have to register with the regulator or appoint a representative or a data protection officer?
8. Breach: who is told, and within what time.
9. Differences from the core checklist: one row each, to add to the review.

## Research method

1. Use the `wolfpack:scout` agent when available, with the market list and the questions above; it writes `.wolfpack/research/privacy-<market>.md`. Otherwise research yourself.
2. Primary sources first: the law's official text, then the regulator's guidance. Secondary sources (law firm blogs, trackers) only to find the primary one.
3. Cite every claim with URL and access date. A claim with no source is not used.
4. Note the date the law or amendment takes effect; some laws are passed but not yet in force.
5. Re-check after six months, and when the brief adds a market.
6. Anything the sources leave open goes under "For a lawyer" in the research note and the review.

## Where a lawyer should look

The pair cannot settle these from sources alone; list them for the user to take to a lawyer in the relevant market:

- the choice of legal basis for a purpose where several could fit (especially "legitimate interests");
- whether the product falls under a law's size or revenue thresholds;
- transfer mechanisms and the contracts behind them;
- children's age checks and parental consent design;
- special-category data (health, biometrics) and any sector law;
- the final wording of the privacy notice and terms;
- whether registration, a representative or a data protection officer is required;
- any regulator inquiry or breach notification.
