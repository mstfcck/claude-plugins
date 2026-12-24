# Platform matrix

One row per target platform in the brief. Fill it from research (the `wolfpack:scout` agent or web search, writing `.wolfpack/research/platforms.md`), each cell with its source URL and date. Values that are not known yet are `Pending`. Keep the result short and link it from the profile's platform row.

| Platform | Form factor / input | Minimum version | Toolchain needed | Distribution channel | Policy documents to check | Research date |
|---|---|---|---|---|---|---|
| iOS / iPadOS | phone, tablet; touch | Pending | Xcode on a Mac; Apple Developer Program | App Store, TestFlight | App Store Review Guidelines; App Store Connect help | |
| Android | phone, tablet; touch | Pending (API level) | Android SDK; Play Console account | Google Play; other stores; sideload | Google Play Developer Policy Center; Play Console help | |
| Web | any; pointer, touch, keyboard | browser target (see `web.md`) | none beyond the stack | a URL; optional PWA install | browser vendors' PWA and permission docs | |
| macOS / Windows / Linux | desktop; keyboard, pointer | Pending | per OS; signing certificates | Mac App Store, Microsoft Store, direct download, package managers | the store's policies; OS code-signing and notarization docs | |
| TV | 10-foot; remote / D-pad | Pending | vendor SDK | tvOS App Store, Google TV / Android TV via Play, Samsung (Tizen), LG (webOS), Amazon (Fire TV), Roku | each vendor's app requirements and certification guide | |
| Watch / car | glance; crown, voice, touch | Pending | vendor SDK | paired with the phone app's store | watchOS and Wear OS guidelines; CarPlay and Android Auto rules | |
| Browser extension | inside a browser | browser versions | none beyond the stack | Chrome Web Store, Firefox Add-ons, Edge Add-ons, Safari (via App Store) | each store's program policies; the manifest version it requires | |

Delete rows that are not targets. Add a row for anything else the brief names.

## What to look up per row

- **Minimum version:** what the store currently requires new submissions to target or build with, and what share of the brief's users and markets each candidate minimum leaves out. Use the vendor's published distribution data or a dated third-party source, cited.
- **Toolchain and accounts:** what the user must own or pay for (developer program fees, a Mac for iOS builds, signing certificates). Fees and their amounts are research; a paid account is a Foundational decision.
- **Device features:** for every feature the MVP needs (camera, location, Bluetooth, background audio, notifications, NFC, in-app purchase), whether each target supports it, from which version, and which permission or entitlement it needs.
- **Input and form factor:** touch, keyboard, pointer, remote, voice. This drives design (focus states on TV, hover never required on touch) and accessibility.
- **Review and release:** whether there is a review, roughly how long it takes (dated), and whether staged rollout and beta channels exist.

## Choosing minimum versions

| Lower minimum | Higher minimum |
|---|---|
| more of the brief's users can install it | newer APIs without fallbacks; less testing |
| more version checks and fallbacks in code | users on older devices are left out |
| older devices to test on | may be required anyway by the store's current rules |

Recommend the highest minimum that keeps the brief's users, with the share left out as a number and its source. Record it with `wp decide`.

## Cross-platform code

- Keep platform-specific code behind one interface per feature, with an implementation per platform and a fallback.
- Guard every platform-only API: a runtime platform or version check, or feature detection on web.
- A plugin or package that wraps a native feature: check that it supports every target and minimum version, and when it was last maintained.
- Test on each target, on the oldest supported version where practical. What cannot be tested here is `not verifiable`, with the steps for the user.

## Pitfalls

- Building and testing on one platform until the end, then finding a target lacks a feature the MVP depends on.
- Raising the minimum version as a side effect of a dependency upgrade. Check the dependency's own minimum when it changes.
- Assuming a web app on TV or in a car behaves like a desktop browser.
- Forgetting the accounts and machines the user needs before the first build can run.
