# EVOLA V30 — Global search (F12)

Base: `evola-website-v29.zip`. All 64 source pages retained; original V29 untouched. New public site search is provided through the shared header. No server, external search service, cookies or CMS are required for this feature.

## Implementation
- `components/search.js`: shared localized search dialog, local index loader, case-insensitive Unicode search, multiple terms, partial-word matching, title/heading-weighted ranking, results count, contextual excerpts, empty state, loading/error/retry, clear, Escape, and focus restoration. Links retain `?lang=...`.
- `assets/js/search-index/{en,hy,ru,ka}.js`: four generated indexes with 57 public content pages per language. The six fictional station detail pages and the 404 page are excluded deliberately. The index covers static localized main-page content, not live API data, user submissions, hidden external records, or all text generated only at runtime. Existing translations are reused; this is not a new linguistic review.
- `tools/build-search-index.py`: generator reads the shared and page dictionaries and HTML. Run `python tools/build-search-index.py` after changing page content/translations (Python with `beautifulsoup4` required for build only). Search runtime itself needs no Python. The selected language index loads only when a valid search query is entered. Each index is cached in memory after successful loading.
- `components/header.js`, `components/layout.js` and 64 HTML script references: single shared search entry and initialization; no duplicate search component per language.
- `assets/css/locale.css`: theme-token-based dialog and responsive search button; header collapses to the existing mobile menu at widths up to 1360 px (previously 1250 px). The ten other existing CSS files are byte-identical to V29. Existing functional JS modules are unchanged.
- Fixed 29 previously unresolved translation keys used by 404, terms, privacy, cookies and public-offer pages; moved these common keys from article-market to shared namespace and updated references in those five pages and article-market. Existing document content and legal draft status remain unchanged.

## Verification
- 256 page/language initializations in Chromium: all search buttons/dialogs present, accessible labels match the active language, no unresolved declared localization keys or JS page errors detected.
- 5,632 closed-dialog document-width and search-button-boundary checks: 64 pages × 4 languages × 11 widths (360, 390, 430, 768, 1024, 1250, 1251, 1360, 1361, 1440, 1920) × 2 themes. No horizontal overflow beyond test tolerance or search-button clipping detected.
- 16 representative full search UI scenarios (index, pricing, privacy, map × 4 languages). 64 positive query checks; required target links found with the correct locale. All scenarios include lazy load/error/retry, cache reuse, empty results, clear, focus, Escape and close. Open-dialog width checks at seven sizes and two themes: 224 checks; all passed. Actual index JS files used. The load boundary was simulated by the harness because environment navigation is blocked.
- 108 regression scenarios inherited from V29 at 360 × 640 px: 108 passed (pricing, ROI, map demo, login, tabs, forms, localized resource/equipment/integration search, 404 section search).
- 93 JavaScript files: `node --check` passed. 1,482 static local HTML references checked; all targets exist. 64 pages retained.
- Raw results: `V30-browser-tests.json`, `V30-mobile-interactions.json`. Test records include example result counts and links.

## Limitations and manual acceptance
Chromium used an isolated `set_content` harness with inlined source scripts/styles, simulated storage and actual search index content supplied at the script-loading boundary. Direct browser navigation (including local URL / route) was blocked by the environment (`net::ERR_BLOCKED_BY_ADMINISTRATOR`). Real HTTP/file script loading, clicking results and navigation in an ordinary browser must be confirmed manually. Not tested on physical iOS/Android or Safari. Geometry checks do not amount to a pixel-by-pixel visual comparison. Search index excludes live station data and does not perform morphological stemming, typo correction or full linguistic validation. Existing untranslated source content may appear in excerpts. No CMS automation yet; regenerate indexes after content changes.

Manual acceptance: unpack the archive into a new directory; open index.html or serve the directory via a local HTTP server. Choose a language, click the magnifier, search for localized pricing, billing, OCPP and privacy terms, verify a result opens in the selected language; test no results, clear, Escape, both themes and mobile navigation.
