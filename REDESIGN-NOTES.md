# Hilltop Vault — beta redesign notes

A concept build for hilltopmanagementgroup.com. Everything lives in one file, `v1-vault.html`, with no build step. Open it in a browser or drop it on any static host.

## What the current site is

- Astro static site, white ground, navy (#170f49) and teal (#3abfb0), Overpass + IBM Plex Mono.
- No imagery, no motion, no product visual. Seven pages: home, the problem, how it works, calculator, who we serve, about, contact, plus sources & disclosures.
- The copy is strong and unusually well sourced. It reads like a memo. It does not read like money.

## Research takeaways that shaped the beta

- Premium fintech and private-markets brands that win design awards commit to a single aesthetic conviction and execute it at every scale, rather than adding decoration to a template.
- Luxury cues in finance: black or near-black grounds, gold or brass accents, high-contrast serif display type, restrained motion with slow easing. Gold, black and white measurably raise perceived value.
- 2026 patterns that feel expensive when done well: kinetic typography, scroll-driven reveals, live-number counters, custom cursors, generative canvas backgrounds, grain, marquee "trust rails".
- Benchmark fintech sites lead with quantified outcomes and treat compliance disclosures as design elements. Buried legal copy reads as a category weakness.
- Counter-signal: advice for sub-$1B PE firms says animated hero sequences add complexity without credibility. The beta answers this by making the motion mean something, capital moving from idle to working, rather than decorative.

## The concept

**A vault at night, interleaved with ledger paper.**

- **Idle is steel, working is brass.** Every visual on the page encodes the thesis. Particles in the hero start grey-blue and slack in a "sweep pool", then accelerate along brass ledger lines as they turn into working capital. The 0.38% vs 3.53% bar chart uses the same two colors.
- **Sections alternate** between the obsidian vault (#0B0F14) and bone ledger paper (#EDE7DB), like an annual report set beside a terminal. A thin brass margin rule runs down the left of every section.
- **Type.** Bodoni Moda for display (a Didone, the face of expensive print), Schibsted Grotesk for body, IBM Plex Mono for figures and labels. Italic champagne emphasis on the one phrase in each headline that carries the argument.
- **Motion budget.** One orchestrated moment at load (headline words rise, brass lines draw, counters run). Scroll reveals are subtle translate + fade from a visible resting state. Magnetic buttons, hover glow on profile cards, a lagging brass ring cursor on pointer devices. All of it respects `prefers-reduced-motion`.
- **The calculator is live** and shareable: sliders write the scenario into the URL, the copy button copies it, and the Calendly button carries the numbers into the booking as a pre-filled answer.
- **Disclosures stay prominent.** Sources, footnote markers on every number, and the full regulatory text are in the footer, styled, not hidden.

## Palette

| Token | Hex | Role |
|---|---|---|
| Vault | #0B0F14 | Primary ground |
| Ink | #131A23 | Raised dark surfaces |
| Bone | #EDE7DB | Paper sections |
| Brass | #C9A65B | Working capital, accents, CTAs |
| Champagne | #EBD9A6 | Italic emphasis, key figures |
| Steel | #6F84A3 | Idle capital, de-emphasized data |

## Things to confirm before this goes anywhere near production

1. **Email address.** The live site obfuscates it. The beta uses dan@hilltopmanagementgroup.com, inferred from the Calendly handle.
2. **Calculator formula.** The beta computes gross = idle balance × (3.53% − current yield), and net = idle balance × (3.53% − 0.50% − current yield), which matches the stated assumptions. The live site's displayed defaults ($840,000 gross, $740,000 net at $100M / 20% / 0.38%) don't reconcile with those assumptions, so the formula needs a decision.
3. **Yield differential headline.** The live site says "~4 pts". 3.53 − 0.38 is 3.15 pts, so the beta says ~3.15 pts and keeps the ~4% figure for the 18-month tier only.
4. **LinkedIn URL.** Placeholder link in the contact section.
5. **Fonts.** Loaded from Google Fonts. Self-host for production.
6. **Single page.** The beta collapses the seven pages into one scroll for the concept. Splitting it back into routes is straightforward; the sections are self-contained.
