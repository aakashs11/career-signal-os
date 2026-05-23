# Design - Career Signal OS

Locked Hallmark design system. Future Hallmark runs read this file first; pages defer to it. Amend intentionally because this file is the rule.

## System

- Genre: atmospheric.
- Macrostructure: Workbench for app pages.
- Theme: custom Terminal/Bloom hybrid for a private career intelligence console.
- Axes: dark carbon paper / differentiated app typography / signal-green accent with amber used only as a small status marker.

## Tokens

`apps/web/app/globals.css` is the source of truth. The canonical token family is:

```css
:root {
  --color-paper: oklch(13% 0.012 162);
  --color-paper-2: oklch(17% 0.014 162);
  --color-paper-3: oklch(22% 0.016 162);
  --color-ink: oklch(94% 0.008 158);
  --color-ink-2: oklch(76% 0.011 158);
  --color-rule: oklch(31% 0.014 162);
  --color-accent: oklch(74% 0.155 157);
  --color-accent-ink: oklch(12% 0.012 162);
  --color-focus: oklch(80% 0.145 82);
  --font-display: "Space Grotesk", "Inter", "Avenir Next", sans-serif;
  --font-body: "Inter", "Avenir Next", sans-serif;
  --font-mono: "JetBrains Mono", ui-monospace, monospace;
}
```

## Interface Rules

- The logo is an abstract routing mark, not a monogram.
- App pages lead with the working surface, not a marketing hero.
- Applications page priority is strict: compact header -> Live Discovery -> optional More Tools -> Decision Queue.
- Secondary controls such as workflow graph, saved queue filters, country portals, and manual add stay collapsed unless the user asks for them.
- Saved-search templates also stay collapsed; reveal them as a recall aid, not as first-viewport navigation.
- Type hierarchy uses `Space Grotesk` for page and section heads, `Inter` for readable body copy, and `JetBrains Mono` only for labels/status/counts.
- Metadata color has job-row semantics: company uses warm amber, location uses restrained blue, source/status uses signal green, and long body text stays neutral.
- Copy must name behavior, freshness, cost, and evidence. No invented metrics.
- Source credibility is a visual hierarchy: verified career pages first, live job results second, Reddit/news as weak signals.
- Avoid decorative cards. Use panels only when they contain an action, table, queue, or evidence list.

## CTA Voice

- Primary: quiet filled surface, 44px minimum height, same rhythm as inputs.
- Secondary: outlined chip, no oversized pill styling.
- Scan/search actions should feel operational, not promotional.

## Motion

- Motion-cut baseline with small opacity/transform transitions only.
- No animated decorative logo by default.
- Reduced-motion fallback disables all non-essential animation.
