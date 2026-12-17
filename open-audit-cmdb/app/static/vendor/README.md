# Vendored third-party assets

These files are bundled so the CMDB UI works without any CDN access.

| Library | Version | License | Files |
|---|---|---|---|
| Bootstrap | 5.3.9 | MIT | `bootstrap/` |
| jQuery | 3.7.1 | MIT | `jquery/` |
| DataTables (+ Bootstrap 5 integration) | 2.3.8 | MIT | `datatables/` |
| Inter (via @fontsource/inter) | 5.3.2 | SIL OFL 1.1 | `inter/` |
| Lucide icons (selected SVGs, via lucide-static) | 1.93.0 | ISC | `../icons/lucide/` |

Each directory contains the upstream license file. Source map references were removed from the
minified Bootstrap files.

To update, run `npm pack <package>@<version>`, extract it, and copy the same files over.
