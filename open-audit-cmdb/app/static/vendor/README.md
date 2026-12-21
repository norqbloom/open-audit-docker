# Vendored third-party assets

These files are bundled so the CMDB UI works without any CDN access.

| Library | Version | License | Files |
|---|---|---|---|
| Bootstrap | 5.3.9 | MIT | `bootstrap/` |
| jQuery | 3.7.1 | MIT | `jquery/` |
| DataTables (+ Bootstrap 5 integration) | 2.3.8 | MIT | `datatables/` |
| IBM Plex Sans JP (weights 400/600, via @fontsource/ibm-plex-sans-jp) | 5.3.2 | SIL OFL 1.1 | `ibm-plex/` |
| IBM Plex Sans / IBM Plex Mono (Latin, via @fontsource/ibm-plex-sans 5.3.1 / ibm-plex-mono 5.3.2) | 5.3.x | SIL OFL 1.1 | `ibm-plex/` |
| Lucide icons (selected SVGs, via lucide-static) | 1.93.0 | ISC | `../icons/lucide/` |

Each directory contains the upstream license file. `ibm-plex/ibm-plex.css` is generated from the
fontsource CSS: only the woff2 files are kept (the browser downloads just the unicode-range subsets a
page uses), and the Latin-only IBM Plex Sans / Mono faces are declared at the end. Source map references were removed from the
minified Bootstrap files.

To update, run `npm pack <package>@<version>`, extract it, and copy the same files over.
