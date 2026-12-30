# Vendored third-party assets

These files are bundled so the CMDB UI works without any CDN access.

| Library | Version | License | Files |
|---|---|---|---|
| Carbon Design System styles (@carbon/styles, g10 theme, selected components) | 1.122.0 | Apache-2.0 | `carbon/` (built from `../../../carbon/carbon.scss`) |
| Carbon icons (selected SVGs, via @carbon/icons) | 11.94.0 | Apache-2.0 | `../icons/carbon/` |
| Carbon web components (@carbon/web-components: ui-shell, skip-to-content, button, text-input, select, checkbox, notification, breadcrumb, tag, link, tabs, search, pagination, popover, modal; bundled with esbuild, includes Lit 3 (BSD-3-Clause), @lit/context (BSD-3-Clause), lodash-es (MIT), @floating-ui (MIT), tslib (0BSD), @carbon/icons / icon-helpers / utilities (Apache-2.0)) | 2.70.0 | Apache-2.0 | `carbon/carbon-web-components.min.js` (built from `../../../carbon/web-components.js`; the bundled packages' license notices are at the end of the file) |
| DataTables (core only: paging/sorting/search engine, no styling) | 2.3.8 | MIT | `datatables/` |
| jQuery (required by the DataTables browser build) | 3.7.1 | MIT | `jquery/` |
| IBM Plex Sans JP (weights 400/600, via @fontsource/ibm-plex-sans-jp) | 5.3.2 | SIL OFL 1.1 | `ibm-plex/` |
| IBM Plex Sans / IBM Plex Mono (Latin, via @fontsource/ibm-plex-sans 5.3.1 / ibm-plex-mono 5.3.2) | 5.3.x | SIL OFL 1.1 | `ibm-plex/` |

Each directory contains the upstream license file. `ibm-plex/ibm-plex.css` is generated from the
fontsource CSS: only the woff2 files are kept (the browser downloads just the unicode-range subsets a
page uses), and the Latin-only IBM Plex Sans / Mono faces are declared at the end.

To update, run `npm pack <package>@<version>`, extract it, and copy the same files over. The Carbon
CSS and web components are built instead: see `../../../carbon/README.md` (versions are pinned in
`../../../carbon/package.json` and `package-lock.json`).
