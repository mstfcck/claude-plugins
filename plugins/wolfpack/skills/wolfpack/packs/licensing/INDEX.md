# Licensing pack

Standard: no single standard; built on SPDX licence identifiers and expressions (SPDX specification 3.0, list at spdx.org/licenses) and, for marking a repository's own files, the REUSE specification (reuse.software; check its current version). Licence and trademark law differ by country.

**This is not legal advice.** The pair finds the licence of each dependency and asset, checks the obvious conflicts, and lists what a lawyer should look at.

## When it applies

Always `light` once the product has third-party dependencies, fonts, images, icons, datasets or AI-generated assets. `full` when the product is distributed (an app, a download, a library, firmware, a container image given to customers), is itself open source, uses copyleft code, or launches under a public name.

## Light: self-check while building

1. A new dependency's licence is known (SPDX id) and compatible with the product's own licence and how it is distributed (`ref/compatibility.md`).
2. No code copied in from elsewhere (a repo, a blog, an answer site, an AI answer that reproduces a known source) without its licence and attribution.
3. Each font, image, icon, sound, dataset or generated asset has a recorded source and licence (`ref/assets-and-content.md`).
4. Attribution and NOTICE obligations are met where the product ships: a licences screen, a `NOTICE` or `THIRD_PARTY_LICENSES` file.
5. Nothing GPL or AGPL goes into a closed-source product that is distributed or offered over a network without the user's recorded decision.

## Full: licence choice and the scan

1. **The product's own licence** is a Foundational decision (`wp decide --class foundational`): proprietary (all rights reserved), permissive (MIT, Apache-2.0), weak copyleft (MPL-2.0, LGPL), strong copyleft (GPL), network copyleft (AGPL), or source-available. Give 2–3 options with what each allows others to do, and recommend one.
2. **Distribution model** is written down: SaaS only, client app or download, library, on-premise, embedded. It decides which copyleft obligations trigger.
3. **Scan dependencies** with the ecosystem's tool (for example `license-checker` for npm, `pip-licenses` for Python, `cargo deny` for Rust, `licensee` for a repository's own licence, REUSE for marking files). Check the tool's current options in its docs. Put the command in the profile's Tools column and keep an allow list and a deny list.
4. **Name check** before a public launch (`ref/name-and-trademark.md`).

Profile row, "Scope / level": own licence, distribution model, scan tool, for example `Proprietary · SaaS + iOS app · license-checker allow list in .wolfpack/licensing/allow.json`.

## The lens review (`lens:licensing`)

1. List what the diff adds: dependencies (direct and the transitive ones the scan reveals), copied code, assets, datasets, model weights.
2. For each: SPDX id, source URL, result against the compatibility table, and the obligation it brings (attribution, NOTICE, source offer, same licence for changes).
   - `pass`: licence found at the source and compatible; obligation met (file:line).
   - `fail`: unknown licence, incompatible, or obligation missing. Name the fix: replace, remove, add attribution, or a user decision.
   - `not verifiable`: dual licences, custom terms, commercial licences, AI tool terms. List it for the user and a lawyer.
3. Run the scan; record the command and its result.

Rules: "no licence found" means no permission, not "free"; a package's metadata can be wrong, so check the LICENSE file at the source for anything unusual; accepting a copyleft obligation or a risk is the user's call, recorded with `wp decide`.

## Sections (`ref/`)

| File | Read it when the work has |
|---|---|
| `compatibility.md` | a new dependency, copied code, choosing the product's own licence, a copyleft licence anywhere |
| `assets-and-content.md` | fonts, images, icons, sounds, video, datasets, model weights, AI-generated assets, user uploads |
| `name-and-trademark.md` | naming the product, a store listing, a domain, a public launch |
