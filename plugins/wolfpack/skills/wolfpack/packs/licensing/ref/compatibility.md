# Licence compatibility

A summary in our own words to sort licences quickly, not legal advice. For anything that is not a plain permissive licence, read the licence text itself (spdx.org/licenses links to it) and, when money or a release depends on it, ask a lawyer. Licence texts of a given version do not change, but the way a product uses code does: re-check when the distribution model changes.

## Families

| Family | Examples (SPDX) | What it asks of the product, in short |
|---|---|---|
| Public domain–like | `0BSD`, `Unlicense`, `CC0-1.0` | nothing, or almost nothing |
| Permissive | `MIT`, `BSD-2-Clause`, `BSD-3-Clause`, `ISC`, `Apache-2.0`, `Zlib` | keep the copyright notice and licence text when shipping; Apache-2.0 also asks to keep its NOTICE file and gives a patent licence |
| Weak copyleft, file level | `MPL-2.0`, `EPL-2.0` | changes to those files are shared under the same licence; the rest of the product can be closed |
| Weak copyleft, library level | `LGPL-2.1-only`, `LGPL-3.0-or-later` | changes to the library are shared; the user must be able to swap in their own version of the library (dynamic linking usually makes that easy; static linking needs care) |
| Strong copyleft | `GPL-2.0-only`, `GPL-2.0-or-later`, `GPL-3.0-only`, `GPL-3.0-or-later` | when the combined work is distributed, the whole of it is offered under the GPL with source |
| Network copyleft | `AGPL-3.0-only`, `AGPL-3.0-or-later` | like GPL, and also triggers when users interact with a modified version over a network |
| Source-available, not open source | `BUSL-1.1`, `SSPL-1.0`, Elastic License, "Commons Clause" additions | use restrictions (often no competing hosted service); read the terms; usually a user decision |
| Non-commercial or no-derivatives | `CC-BY-NC-4.0`, `CC-BY-ND-4.0` | not usable in a commercial product, or not changeable; rarely fit software |
| No licence | — | no permission at all; treat as unusable until the author grants a licence |

## When copyleft triggers

| Distribution model | Permissive | Weak copyleft | GPL | AGPL |
|---|---|---|---|---|
| Internal tool, never given out | fine | fine | fine | fine, unless people outside use a modified version over the network |
| SaaS (code runs only on our servers) | fine | fine | usually no source duty | source duty for modified AGPL code that users reach over the network |
| App, download, desktop, mobile | notices | share changes to those files or the library; allow relinking for LGPL | the whole combined app under GPL with source: usually incompatible with a closed app | same as GPL, plus the network rule |
| Library others include | notices | as above | users of the library inherit GPL | as GPL |
| Embedded, firmware, on-premise | notices | as above, plus relinking or install information for some versions | as app | as app |

App stores: some store terms have been argued to conflict with GPL terms. Look up the current situation for the store before shipping GPL code there.

## Combining licences in one product

Read "A → B" as "code under A can go into a product licensed B".

| Into a product licensed → | Proprietary | MIT / BSD | Apache-2.0 | MPL-2.0 | GPL-2.0-only | GPL-3.0 | AGPL-3.0 |
|---|---|---|---|---|---|---|---|
| MIT, BSD, ISC | yes | yes | yes | yes | yes | yes | yes |
| Apache-2.0 | yes | yes, the product as a whole carries Apache terms for that part | yes | yes | **no** (widely held incompatible) | yes | yes |
| MPL-2.0 | yes, file level | yes, file level | yes, file level | yes | yes, through MPL's secondary licence clause unless the file says otherwise | yes, same | yes, same |
| LGPL | yes, with relinking | yes, with relinking | yes, with relinking | yes | check version | yes | yes |
| GPL-2.0-only | **no** if distributed | no | no | no | yes | **no** | no |
| GPL-2.0-or-later / GPL-3.0 | **no** if distributed | no | no | no | only `-or-later` as GPL-2.0 | yes | yes |
| AGPL-3.0 | **no** if distributed or offered over a network | no | no | no | no | yes, with the AGPL network clause kept for that part | yes |

Where the table says "no" or "check", the outcome is a user decision: replace the dependency, keep it out of the shipped product, buy a commercial licence if offered, or change the product's licence.

## Obligations checklist when shipping

1. Copyright notices and licence texts of all shipped dependencies are included (a licences screen in the app, a file next to the binary, or both).
2. Apache-2.0 `NOTICE` files are carried forward.
3. For LGPL, MPL and GPL parts: source of those parts (and our changes) is offered the way the licence asks.
4. Changes we made to a copyleft file are marked as changed.
5. Our own files carry our licence header or an SPDX line (`SPDX-License-Identifier: MIT`); REUSE can check this.

## Pitfalls

- Package metadata says MIT, but the repository's LICENSE says something else, or a subfolder has another licence.
- Dual licences (`MIT OR GPL-3.0`): we choose one; record which.
- `-only` vs `-or-later` matters for GPL versions.
- Transitive dependencies: the scan, not the direct list, is the truth.
- Container images ship the base image's packages too, with their licences.
- Fonts, icon packs and model weights have licences of their own: `assets-and-content.md`.
