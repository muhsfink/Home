# Keeler Electric

Marketing site for Keeler Electric, a licensed electrical contractor.

- `index.html` — the entire site: one self-contained file, no build step, no external
  requests. Open it in a browser or drop it on any static host (Netlify, Vercel,
  Cloudflare Pages, S3, or a plain web server).

## Design system

Composed like a drafting sheet: hairline frame, monospace annotations, a title block
footer. Services are rendered as an electrical panel schedule; the hero is an animated
single-line diagram. Palette is graphite black with a copper accent and verdigris for
technical data. Light theme is a whiteprint variant — both themes are token-driven and
follow the visitor's system setting.

## Before launch

Placeholders that need real values (all listed in the footer "sheet notes" block):

- Phone number, email address, license number, service area
- Work log entries in section E
- The work order form is client-side only; wire `#wo` to a form service
  (Formspree, Basin, Netlify Forms) or your own endpoint.
