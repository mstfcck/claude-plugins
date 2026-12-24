# Store and platform policy

Store rules decide whether users can get the product at all. They change often and are enforced at review, so a late surprise can mean redesigning a flow. Research them for the product's sensitive areas before design locks those flows, and again before each submission.

## Where to look

Always the store's own official pages, found from the vendor's developer site. Record the exact URL and date you read in `.wolfpack/research/store-<name>.md`.

| Channel | Documents to read |
|---|---|
| Apple App Store (iOS, iPadOS, macOS, tvOS, watchOS, visionOS) | App Store Review Guidelines; App Store Connect help (privacy details, age rating, export compliance); Human Interface Guidelines where review cites them |
| Google Play (phones, tablets, Google TV / Android TV, Wear OS) | Developer Policy Center; Play Console help (Data safety form, target API level, content rating, families policies); the form-factor quality guidelines |
| Chrome Web Store | Program Policies; the extension manifest and permission docs |
| Firefox Add-ons, Edge Add-ons | each store's add-on policies |
| Microsoft Store | Microsoft Store Policies |
| Samsung (Tizen), LG (webOS), Amazon (Fire TV), Roku | each vendor's app submission requirements and certification test cases on its developer portal |
| Web | no store, but browser permission prompts, PWA install rules and the platform owner's rules for web apps in its app (research per browser) |

Secondary sources (developer blogs, forum posts) can point to a rule; cite the official page for the rule itself.

## What to check, by area

| Area | Questions to answer from the policy |
|---|---|
| Payments | Must digital goods or subscriptions use the store's billing? What is allowed for physical goods, services, donations? Do rules differ by country? |
| Accounts | Is sign-in allowed before showing value? Must the app offer in-app account deletion? Is a specific sign-in option required when third-party sign-in is offered? |
| Privacy and tracking | What privacy declarations are required (Apple privacy details, Google Data safety)? Is a tracking consent prompt required? Is a privacy policy URL required? |
| Permissions | Which permissions need a justification or a declaration form (background location, SMS, call log, accessibility services, all-files access)? |
| Children | Does the app target or attract children? Which family or kids programme rules apply (ads, analytics, parental gates)? |
| User-generated content | Must there be reporting, blocking and moderation? |
| Content rights | Streaming, downloading, or linking to third-party content: what proof of rights does review ask for? |
| Minimum functionality | Is a thin wrapper around a website, or a template app, rejected? |
| Health, finance, gambling, crypto, VPN | Is a licence, an organisation account, or extra review needed? |
| Technical | Required target or SDK level; 64-bit or architecture rules; extension manifest version; size limits. |
| Listing | Screenshots per device size and locale, age rating questionnaire, descriptions, support URL. |
| Export | Encryption or export compliance questions. |

Mark each row Applies / Does not apply (with reason) / Pending. A row that applies becomes a requirement in the brief's constraints or an acceptance criterion in the slice that builds the flow.

## Before submitting

- [ ] Research for every channel is less than six months old, or re-checked now.
- [ ] Every permission in the manifest is used, and its reason string says why in plain words.
- [ ] Privacy declarations match what the code actually collects, including SDKs (analytics, crash reporting, ads). Bring in the privacy pack.
- [ ] Account deletion, sign-in options and payment flows match the rules found.
- [ ] Age rating answered honestly; children's rules applied if relevant.
- [ ] A reviewer can use the app: a demo account or demo mode, and notes for the reviewer.
- [ ] Listing assets exist for every required device size and supported language.
- [ ] The build targets the store's currently required SDK or API level.

## Rules

- A policy statement in a review or the brief carries its URL and date. "I think Apple allows it" is not a fact.
- A rule that conflicts with the brief is P2: tell the user what it blocks and the options (change the flow, change the channel, accept the risk). They decide; record it with `wp decide`.
- Never advise hiding behaviour from review.
- Legal questions behind a rule (tax, licences, gambling, health) are flagged for professional advice; Wolfpack research is not legal advice.
