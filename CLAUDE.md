# CLAUDE.md

## UI デザイン

- CMDB 画面（`open-audit-cmdb/app/templates/`）の UI は、IBM Carbon Design System v11（g10 テーマ）に準拠したデザインシステム「CMDB Console」に従う。
- 画面・テンプレート・スタイルを作る、直す、レビューするときは、必ず `.claude/skills/cmdb-design-system/SKILL.md` を読み、そこに書かれた順で `reference/` を参照する。
- Carbon のコンパイル済み CSS と `cds--` クラスで組み、色・余白・文字サイズは直接書かずに Carbon の CSS 変数（`var(--cds-*)`）を使う。
- デザインシステムにない部品や値が必要になったら、実装する前に提案して確認を取る。
