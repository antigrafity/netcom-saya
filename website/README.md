# Netcom Scinergy Newsantara – company website

Static website (HTML, CSS, vanilla JS). No framework and no npm packages; the build script needs only Python 3.

## Run locally

```bash
python3 build.py           # writes the site to ./dist
python3 build.py --serve   # build + serve on http://localhost:8000
```

Upload the contents of `dist/` to any static host (Netlify, Vercel, GitHub Pages, cPanel).

## Where to edit

| What | File |
|---|---|
| Company name (one place) | `COMPANY` in `build.py` |
| Header / footer | `src/partials/` |
| Page content | `src/pages/*.html` |
| 8 solution pages | `src/solutions.json` |
| Job openings | `src/careers.json` (from `Lowongan_V1.1.xlsx`) |
| Colours, layout | `assets/css/style.css` (brand colours are at the top) |
| Shared blocks (mega menu, hero dashboard, solution tabs, timeline, CTA) | functions in `build.py` |
| Menu, tabs, filters, form behaviour | `assets/js/main.js` |

Brand colours come from the logo: navy `#162E54`, red `#BA1A1A`, bright red `#E81C1C` (on dark).
Photos: Unsplash License or CC0 (free for commercial use), chosen to match the solutions; list in `assets/img/photos/CREDITS.md`. Photos per solution are set in `SOLUTION_PHOTOS` in `build.py` as [main, gallery, gallery]. All photos are people-free.
Fonts: Sora for headings and Inter for text (both SIL Open Font License), self-hosted in `assets/fonts/`.

## Before launch

Search for `TODO` in `src/` for content that still needs real data:
- Leadership team, certifications, "Numbers" section (left out until real data exists)
- Office address, phone, email, business hours, WhatsApp number, company profile PDF
- Careers email, benefits, training policy
- Warranty length in the FAQ, and the "outside Jakarta" FAQ answer
- Privacy Policy and Terms of Use pages
- Contact form backend: set `data-endpoint` on `#contact-form` in `src/pages/contact.html`
