# Assets and content rights

Code is not the only thing with a licence. Fonts, images, icons, sounds, video, datasets, model weights and AI-generated assets each have terms. Not legal advice; terms of services and stock libraries change, so read the current terms at the source and record the URL and date.

## Asset register

Keep one table (default `.wolfpack/licensing/assets.md`), one row per asset or pack:

```markdown
| Asset | Used where | Source (URL) | Author | Licence (SPDX or terms name) | Terms checked (date) | Obligation | Met where |
|---|---|---|---|---|---|---|---|
| Inter font | web + app UI | github.com/rsms/inter | Rasmus Andersson | OFL-1.1 | 2026-12-16 | ship licence text; no sale of the font alone | /licenses screen |
```

An asset with no row does not ship.

## By asset type

| Type | Usual licences | Check |
|---|---|---|
| Fonts | `OFL-1.1` (most open fonts), commercial desktop/web/app licences | a web licence does not cover embedding in an app; some licences count page views or installs; OFL fonts can be bundled but not sold alone, and reserved names apply to modified versions |
| Icons | `MIT`, `Apache-2.0`, `CC-BY-4.0` (attribution needed), paid packs | attribution text and where it must appear; whether the pack allows use in a logo |
| Stock photos, video, music | the stock site's own licence (standard vs extended) | limits on print runs, merchandise, use in templates or items for resale; model and property releases for recognisable people and places |
| Screenshots of other products, logos | trademark and copyright of their owners | brand guidelines (store badges, "Sign in with" buttons have strict rules) |
| Datasets | `CC-BY-4.0`, `CC-BY-SA-4.0`, `ODbL-1.0`, `CC0-1.0`, custom terms | share-alike licences (ODbL, CC BY-SA) may apply to a database built from them; personal data inside a dataset is also a privacy question |
| Map data and tiles | provider terms, `ODbL-1.0` for OpenStreetMap | attribution on the map; usage limits of the tile server |
| ML models and weights | `Apache-2.0`, `MIT`, model-specific licences (OpenRAIL variants, vendor community licences) | use restrictions, user-count thresholds, naming rules for derived models; the training data's terms |
| User uploads | the product's own terms of service | the terms grant the product the rights it needs to store, show and process uploads; a takedown path exists |

## AI-generated assets and code

- Read the generating tool's current terms: who owns the output, whether commercial use is allowed, and any indemnity. Record the tool, the date and the terms URL in the register.
- Whether AI output can be protected by copyright differs by country and is still changing. If the product depends on owning an asset (a logo, a mascot), flag it for a lawyer.
- Output can reproduce a known work (a recognisable character, a brand, a licensed code snippet). Check prompts that ask for "in the style of" a named artist or for a real brand.
- AI-written code: if a block looks like it came from a known project (comments, odd names, licence header fragments), search for it and treat it as copied code.

## Attribution done right

- Where: the place the licence names (in the app, on the page, in the credits, in the docs). A hidden repository file is not enough when the licence asks for visible credit.
- What: the author, the title, the licence name with a link, and whether it was changed, for CC BY; the full licence text for OFL and most software licences.
- Keep the licence screen generated from the register or the scan, so it does not drift.

## Pitfalls

- "Free" on a download site means free to download, not free to use commercially.
- A designer's mock-up uses a paid font or stock image that was never licensed for production.
- Icons copied from another app's assets.
- Using a game, film or sports logo in marketing screenshots.
- A dataset scraped from a site whose terms forbid it.
