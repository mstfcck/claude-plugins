# WCAG on platforms other than the web

WCAG is written for web content. On other platforms, meet each criterion through the platform's own accessibility support. The W3C note "WCAG2ICT" explains how the criteria read for non-web software; look it up when a criterion's meaning on the platform is unclear. Each platform's own accessibility guideline (Apple Human Interface Guidelines, Material Design, the TV vendor's guide) is research: cite it with URL and date, do not quote numbers from memory as current.

## Where each criterion lands

| WCAG need | iOS / iPadOS | Android | Desktop (macOS, Windows) | Cross-platform frameworks |
|---|---|---|---|---|
| Name, role, value (1.1.1, 4.1.2) | accessibility label, traits, value | `contentDescription`, role via semantics, state descriptions | NSAccessibility; UI Automation properties | Flutter `Semantics`; React Native `accessibilityLabel`/`accessibilityRole`/`accessibilityState` |
| Screen reader | VoiceOver | TalkBack | VoiceOver; Narrator, NVDA, JAWS | Test on each target OS's reader, not one |
| Text size (1.4.4) | Dynamic Type, largest accessibility sizes | system font scale (sp units) | OS text scaling and zoom | Respect the OS scale factor; do not clamp it |
| Keyboard / switch (2.1.1) | Full Keyboard Access, Switch Control | external keyboard, Switch Access | full keyboard navigation | focus traversal order defined in code |
| Reduced motion (2.3.3) | Reduce Motion setting | remove-animations setting | OS reduce-motion setting | read the platform flag |
| Status messages (4.1.3) | accessibility announcements | live regions / announcements | UI Automation notifications | framework's announce API |
| Contrast (1.4.3, 1.4.11) | also check Increase Contrast and dark mode | also check dark theme | high-contrast themes on Windows | check every theme |

Automated scanners per platform (names only; check current versions): Xcode Accessibility Inspector, Android Accessibility Scanner and Espresso accessibility checks, Accessibility Insights for Windows, axe or Lighthouse for web views.

## Touch targets (2.5.8)

- WCAG 2.2 AA: at least 24×24 CSS px, or enough spacing that a 24 px circle on each target does not overlap another target. 2.5.5 (AAA) asks for 44×44.
- Platform guidelines ask for more on touch screens (commonly cited as 44×44 pt on Apple platforms and 48×48 dp on Android). Confirm the current values in the guideline and use the larger of WCAG and platform.
- The hit area counts, not the visible icon: a 16 px icon in a 48 dp touch area passes.

## TV and 10-foot UI

- Every screen is reachable and operable with the remote's arrow keys, select and back. There is no pointer to fall back on (2.1.1).
- A strong, unmistakable focus state on every focusable item, visible from the sofa (2.4.7, and consider 2.4.13).
- Focus moves where the eye expects: no jumps across the screen, no focus lost after closing a dialog or loading a row (2.4.3).
- Back always does what the platform expects and never traps the user (2.1.2).
- Type and targets sized for viewing distance; respect overscan or safe areas from the vendor guide.
- The TV's own screen reader and caption settings: tvOS VoiceOver, Android TV TalkBack, and the smart-TV vendors' readers (Samsung Tizen, LG webOS; look up their current guides). Video needs captions (1.2.2) and, where required, audio description (1.2.5).

## Watch, car and voice

- Small screens make 1.4.10 Reflow and 1.4.4 Resize Text the hard ones: test at the largest text size.
- In-car UIs are governed by the platform's driver-distraction rules (Apple CarPlay, Android Auto). Research them before design.
- Voice-only output still needs text equivalents where a screen exists.

## Pitfalls

- A custom control built from plain views: the screen reader announces nothing or the wrong role. Use the native control or set role, name and state.
- Gesture-only actions (swipe to delete, long press) with no visible alternative (2.5.1).
- Fixed-height containers that clip text at large Dynamic Type or font scale.
- Testing only in the simulator: screen reader behaviour must be checked on a device or marked `not verifiable`.
