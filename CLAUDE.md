# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**Dualign** ("Dual + Align") is William J. Maggio's fractional executive advisory practice, with the tagline "Leadership in Balance." The business helps CEOs, founders, owners, and C-suite leaders align emotional intelligence (Heart) with analytical rigor (Head). This static marketing website features the Lead with Both leadership framework and an interactive Executive Alignment Risk Scan. It brings heart and head to the decisions leaders make about people and performance. Heart and Head remain the framework's two dimensions (labels, scores, quadrant axes, and the 10 assessment questions).

**Domain**: dualign.io
**Repository**: https://github.com/billm84-png/Dualign
**Hosting**: GitHub Pages (deployed from `main` branch)
**Contact**: William J. Maggio, bill@dualign.io, (475) 284-5315

## Development

No build tools, package manager, or local server required. Open any HTML file directly in a browser to view. Deploy by pushing to `main` — GitHub Pages serves from the root.

## Architecture

### File Layout

- 9 public HTML pages: `index.html`, `about.html`, `services.html`, `framework.html`, `contact.html`, `insights.html`, `privacy.html`, `terms.html`, `book.html`, plus the hidden `todo.html`
- `styles.css` — single stylesheet, CSS custom properties in `:root` for theming
- `assessment.js` — interactive Executive Alignment Risk Scan (modal in `framework.html`)
- `generate_insights.py` — regenerates the Insights page from the Substack RSS feed (see Insights Page section)
- `.github/workflows/update-insights.yml` — scheduled GitHub Action that runs the generator and commits changes
- `add_linkedin.py` + `linkedin_posts.json` — curated manager for the homepage "Latest Insights" LinkedIn cards (see LinkedIn Latest Insights section)
- `logo.png`, `headshot.jpg` — static assets
- `CNAME` — GitHub Pages custom domain (`dualign.io`)
- `GOOGLE_SHEETS_SETUP.md` — full backend setup guide (Google Apps Script, Gmail alias, sheet structure)
- `Executive-Alignment-Risk-Scan-Analysis-Logic.docx` — reference document covering scoring rubric, zone classification, decision tree, and all 7 profile variant insight texts

### Key Patterns to Know

**Nav and footer are duplicated across all HTML files.** There is no templating. When changing navigation links, footer content, or the mobile menu script, you must update every HTML file. The nav includes: Home, About, Services, Framework, Assessment, AI Alignment (external link to https://ai.dualign.io/readiness), Insights, Contact, then Book. The Book item is rendered by `book/render_book.py` into the `<!-- BOOK-NAV:START/END -->` region at the end of each `.nav-links` list (never hand-edit it): "Book" on desktop, marked active on book.html, and on phones a featured last item with the cover, the title and the stage's strip label. Insights also appears in the footer link list. Privacy/Terms are footer-only, not in nav. `todo.html` is deliberately hidden from both nav and footer.

**`class="active"` on nav links**: about, services, framework, contact, and insights pages each mark their own nav link with `class="active"`. `index.html`, `privacy.html`, `terms.html`, and `todo.html` do not set an active nav link. Maintain this convention when editing nav markup.

**`GOOGLE_SCRIPT_URL` is defined in three places** — it must stay in sync:
- `assessment.js` (line 2, top-level const)
- `contact.html` (inline `<script>`, line 109)
- `todo.html` (inline `<script>`, line 76)

All three POST to the same Google Apps Script endpoint. The script routes by `type` field: `'contact'` → Contact Inquiries sheet, `'todo'` → Tasks sheet, `'assessment'` → Assessment Leads sheet.

**Mobile menu toggle** is an inline `<script>` at the bottom of every HTML page (identical 3-line snippet toggling `.active` on `.mobile-menu-btn` and `.nav-links`).

### Services Page Structure (services.html)

Six service cards, each following a consistent pattern: description of the engagement → bold **Outcome:** statement. All six cards must have an Outcome. The current card names are:

1. **High-Stakes Transition Strategy & 90-Day Operating Plan**
2. **Operating Rhythm & Execution Discipline**
3. **Fractional COO/CTO — Embedded Operating Leadership**
4. **AI Governance & Operationalization**
5. **Board & US National Security Governance**
6. **CEO/Founder Advisory — The Shadow COO**

When editing service cards, preserve the `<strong>Outcome:</strong>` pattern and keep the description-then-outcome structure.

### Insights Page (insights.html + generate_insights.py)

The Insights page surfaces Bill's Substack essays (feed: `https://williamjmaggio.substack.com/feed`) as excerpt cards that link **out** to Substack. Substack stays canonical (grows subscribers, no duplicate-content penalty); the excerpts + JSON-LD live on dualign.io for SEO/AEO/GEO value.

**Two regions of `insights.html` are machine-generated — do NOT hand-edit them.** They are delimited by HTML comment markers and overwritten on every generator run:
- `<!-- ARTICLES:START -->` … `<!-- ARTICLES:END -->` — the `.insight-card` grid
- `<!-- INSIGHTS-JSONLD:START -->` … `<!-- INSIGHTS-JSONLD:END -->` — the `Blog` + `BlogPosting` JSON-LD

Everything else in `insights.html` (head, nav, footer, CTA) is hand-maintained like the other pages. The generator also rewrites:
- the `<!-- HOME-ARTICLES:START -->` … `<!-- HOME-ARTICLES:END -->` region in `index.html` (the "Long-Form Essays" homepage teaser — latest 3 essays as compact `.linkedin-card`-style cards, no images, linking to Substack + "View all insights" to `insights.html`)
- a marker region in `llms-full.txt` (`<!-- insights:start -->` … `<!-- insights:end -->`)
- the `insights.html` `<lastmod>` in `sitemap.xml`

`generate_insights.py` is **stdlib-only** (no pip installs) so it runs unchanged in CI. Topic labels are keyword-derived (no categories in the feed); excerpts come from the RSS `description` (the Substack subtitle). Regenerate manually with `python3 generate_insights.py`.

**Feed fetch has a fallback (this matters):** Substack sits behind Cloudflare, which **403s the GitHub Actions datacenter IPs** (works locally, fails in CI — the block is IP-based, not User-Agent). So `get_items()` tries the Substack feed directly first (used for local runs), then falls back to **rss2json** (`api.rss2json.com`, free tier, no key) which fetches server-side from an unblocked IP. Both sources normalize through `build_item()` to the same dict. Image URLs are collapsed to their underlying S3 original by `normalize_image()` because the two sources wrap images with different Cloudflare transforms — without that, `insights.html` would flip-flop on every alternating local/CI run. Output is idempotent across both sources.

**Automation:** `.github/workflows/update-insights.yml` runs the generator daily (13:00 UTC) and on manual dispatch, committing changes back to `main` so GitHub Pages redeploys. New essays appear without manual work. Card styling lives in `styles.css` under `/* Insights Page */` (`.insight-card`, `.insights-grid`, etc.).

### LinkedIn Latest Insights (index.html + add_linkedin.py)

The homepage "Latest Insights" section (the LinkedIn one, distinct from the Substack "Long-Form Essays" teaser below it) is **curated, not auto-fed** — LinkedIn has no usable public RSS for a personal profile and no official API for member feeds. `linkedin_posts.json` is the source of truth (newest first). `add_linkedin.py` regenerates three marker-delimited regions from it so they never drift:
- `index.html` `<!-- LINKEDIN-CARDS:START/END -->` — the visible `.linkedin-card` cards
- `index.html` `<!-- LINKEDIN-JSONLD:START/END -->` — the `ItemList` JSON-LD
- `llms-full.txt` `<!-- linkedin:start/end -->` — the AI-search list

**Do not hand-edit those regions** — edit `linkedin_posts.json` (or use the script) and re-render. Only the newest `--max` (default 3) posts show on the homepage; older entries stay archived in the JSON. Usage: `python3 add_linkedin.py <url> --topic "Leadership" --title "…" --blurb "…"` (also `--render`, `--list`, `--remove <url>`, best-effort `--fetch`). Stdlib-only. The intended flow: paste the post URL to Claude → Claude reads it (WebFetch works on individual LinkedIn post URLs) and drafts title/blurb in Bill's voice → runs the script. This satisfies the [[#Branding]] voice rules and keeps editorial control over what reaches the homepage.

### Lead with Both book (book.html + book/render_book.py)

`book/availability.json` is the single source for the book's stage (`preorder`, `available`, `evergreen`), its labels, dates and retailer URL. It is a copy of the shared file in the design review folder, so refresh it with `python3 book/render_book.py --refresh-from <path>` rather than editing it by hand. `render_book.py` (stdlib only) rewrites these regions from it:
- `<!-- BOOK-STRIP:START/END -->` right after `<body>` on all 9 public pages: the announcement strip above the sticky nav. It links to `book.html`, except on `book.html` itself, where it goes to Amazon. At `evergreen` the region renders empty.
- every `<span data-book="order">` and `<span data-book="date">`: the button label and the date line.
- every `<a data-book-href="retailer" href=...>`: the retailer link, and the `book:release_date` meta on `book.html`.
- `<!-- BOOK-NAV:START/END -->` at the end of every page's `.nav-links`: the Book menu item.
- `<!-- BOOK-JSONLD:START/END -->` in `book.html`: the Book JSON-LD, with the offer availability set by the stage.
- `<!-- book:start/end -->` in `llms.txt` and `llms-full.txt`.

**Do not hand-edit those regions.** Change the stage in `availability.json`, run `python3 book/render_book.py`, then `--check` (exits 1 if any page is out of date). `--stage <name>` renders a temporary override for testing; run without it to go back. Every run validates the settings first and renders every page in memory before writing, so a bad file or a missing marker exits 2 and changes nothing. `--refresh-from <path> --check` compares the pages to a shared file without copying it. The stage never changes on a timer. Pages need no JavaScript. `book.js` only counts clicks on `[data-book-place]` links via the existing GA4 tag (`book_link_click`, `book_retailer_click`).

Permanent placements, which stay at every stage: the homepage `#feature` section ("Heart and Head in practice"), the About `#author` note, the Framework `#further` bridge, the Services `#pricing` link to `book.html#decision`, the Insights `#reading` line (outside the generated ARTICLES region) and the footer link "Lead with Both (book)" on every page. The book is not a top-level nav item. Customer stories on these pages stay anonymous.

### Assessment Flow (assessment.js + framework.html)

Multi-step modal: Intro → 10 rating questions (5 Heart, 5 Head) → Lead capture form → Results with quadrant visualization. Auto-opens via `framework.html#assessment`. Each question has a `riskLabel` property shown as context. Scores are percentages of 25 (5 questions × max 5 rating).

**Zone-based profile types** (based on total score out of 50):
- **High-Performance Zone** (total ≥ 40): balanced, heart-heavy, or head-heavy variants
- **Friction Zone** (total 25–39): culture-strong/systems-weak, systems-strong/culture-fragile, or general
- **Fracture Zone** (total < 25): single variant

Within zones, heart/head percentage thresholds (≥60% or <60%) determine the specific variant. There are 7 total profile variants, each with a unique insight narrative. Full scoring logic is documented in `Executive-Alignment-Risk-Scan-Analysis-Logic.docx`.

The results screen's "Book an Alignment Brief" button (in `framework.html`, inside the modal markup) opens https://meet.dualign.io/ in a new tab and does not call `closeAssessment()`, so the person's results stay on screen behind the booking page.

### Homepage Structure (index.html)

The homepage has four main content sections:
- **Hero**: Tagline, CTA buttons, framework visual link
- **Credibility bar**: $450M+, 30+ years, 36 countries
- **"Sound Familiar?"**: Six pain-point cards that mirror the six services (matching icons). These should stay conceptually aligned with the services page.
- **"What People Say"**: Four testimonial cards (anonymous, role-based attribution)

### About Page Structure (about.html)

Sidebar with headshot, LinkedIn link, and four stat cards. Main content includes narrative bio, four "Proven Theses" cards, "Why Dualign" and "How We Work" sections, and credential tags at the bottom. The credential tags should stay aligned with the service offerings.

### Contact Page Structure (contact.html)

Three contact options in order: direct contact methods (phone/email), a "Book a Meeting" card, and a contact form. The card's "Schedule a Conversation" button links to https://meet.dualign.io/, Dualign's booking page (it embeds Microsoft Shared Bookings and is maintained outside this repo), opening in a new tab. Since 2026-12-20 it is the only booking destination on the site; the older personal Outlook `bookwithme` page stays active but is no longer linked. The form POSTs to the Google Apps Script with `type: 'contact'`.

### Assessment CTA Sections

Both `services.html` and `about.html` end with an `.assessment-cta` section linking to `framework.html#assessment`. When editing these CTAs, keep them consistent across pages.

### Backend (Google Apps Script)

A single Google Apps Script endpoint handles all form submissions. Setup details are in `GOOGLE_SHEETS_SETUP.md`. The script uses `GmailApp.sendEmail()` with a Gmail alias (bill@dualign.io via Porkbun SMTP) for all outbound email. Google Sheet has three tabs: "Assessment Leads", "Contact Inquiries", "Tasks". The results email's "Schedule a call" link (plain-text and HTML versions) points to https://meet.dualign.io/, the same destination as the contact page booking button (Apps Script Version 17, 2026-12-20). Assessment submissions include a `sendCopy` flag — when checked, the user receives their results via email.

### Branding

- **Name**: Every public and machine-readable mention (visible copy, meta tags, JSON-LD `name`/`@id`, llms.txt, llms-full.txt, generator templates in `generate_insights.py` and `add_linkedin.py`) uses **William J. Maggio**, never "Bill Maggio". Quoted testimonials keep their original wording.

- **Brand colors**: Navy primary (`--primary`: #1a365d), Heart red (`--heart`: #e53e3e), Head blue (`--head`: #3182ce)
- **Font**: Inter (Google Fonts CDN)
- **Logo**: `logo.png` — 150px height desktop, 90px mobile
- **Responsive breakpoint**: 768px (mobile hamburger menu)
