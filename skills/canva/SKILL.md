---
name: canva
description: 'Use when working with the user Canva account.'
version: 1.0.0
author: Hermes Agent
category: productivity
license: MIT
metadata:
  hermes:
    tags: [canva, design, connector]
    related_skills: []
---

## When to Use
- User asks to browse, search, read, edit, or create/generate designs in their Canva account.
- User asks to connect or check status of the Canva connector.
- User references Canva designs, folders, or uploads.

# Canva (via canva_mcp connector)

## Connect / status
- Check status with `manage_connections(action='status')`. The connector is `canva_mcp`.
- If not connected, connect with `manage_connections(action='connect', connectors=['canva_mcp'])`. OAuth happens in the browser; never ask for credentials.

## Browsing
- All designs (any folder): `connectors__canva_mcp__SEARCH_DESIGNS` with `ownership: 'any'`. Sort by `updated_desc` (default browsing) or `relevance` when using `query` (required pairing: query implies sortBy=relevance).
- Folders: `connectors__canva_mcp__SEARCH_FOLDERS` (no args) returns folder list with ids.
- Folder contents: `connectors__canva_mcp__LIST_FOLDER_ITEMS(folder_id=...)`. Returns designs AND images (uploads).
- Design detail: `connectors__canva_mcp__GET_DESIGN(design_id=...)` (or pass a full share URL).
- Read text: `connectors__canva_mcp__GET_DESIGN_CONTENT(design_id=..., content_types=[...])`. Does NOT work on sheets.

## Editing workflow (transactional)
1. `start-editing-transaction(design_id=...)` → returns `transaction_id`, pages, richtexts, fills, thumbnail.
2. `perform-editing-operations(transaction_id=..., page_index=..., operations=[...], pages=[...])` → applies edits in draft.
3. `commit-editing-transaction(transaction_id=...)` to save (or `cancel-editing-transaction` to discard). Changes are LOST if neither is called.

- `page_index` is 1-based index of the first page being updated.
- `pages` array must be passed through from start-editing-transaction (or last perform call) so responsive/editable flags are known.
- `format_text` operation sets text color via `formatting.color` in hex `#RRGGBB`. Other formatting: font_size, font_weight, font_style, text_align, decoration, strikethrough, line_height, list_marker, list_level, link.
- `replace_text` replaces entire text element; `find_and_replace_text` replaces substrings (preferred for partial changes).
- Text richtexts response does NOT include current color/formatting — you cannot detect which element is blue; apply changes to all text elements when user says "all blue text" and confirm.
- Fills are images (asset_id) — cannot recolor via API. Only text element colors and shape fills that are editable images can be swapped via `update_fill` with a new asset_id.
- Decorative shape elements (e.g. blue accent boxes) in a generated design may NOT appear in the `fills` list returned by `start-editing-transaction` — the API only exposes the main image fill(s). If the user wants to change colors of shapes not in the fills list, they must be edited manually in the Canva editor, or regenerate the design with the desired colors specified in the query.
- After an `update_fill`, the Canva preview/thumbnail may be cached and still show the old image. Advise the user to refresh or check directly in the editor.

## Design generation workflow
1. `generate-design(query=..., design_type=..., user_intent=...)` → returns job_id + candidate list with thumbnails.
2. Show candidates to user; on selection call `create-design-from-candidate(job_id=..., candidate_id=...)` → returns design_id + urls.
3. Then use editing workflow above to modify.
- design_type options include poster, presentation, instagram_post, doc, flyer, logo, resume, etc.
- Keep presentations to 1-5 slides by default (length: "short"); more slides = much longer latency.
- generate-design has no chat context — always include full details in query.

## Asset upload & image replacement
- `upload-asset-from-url(url=..., name=...)` uploads a publicly accessible image URL into Canva. Returns asset_id.
- To change an image's color: API cannot recolor. Workaround: find a similar image with the desired color (e.g. via web search for stock photos), upload via `upload-asset-from-url`, then `update_fill` with the new asset_id in an editing transaction.
- `get-assets(asset_ids=[...])` returns asset metadata including smart_tags and thumbnails — useful to understand what an image depicts before replacing.

## Limitations (no workaround via API)
- **No undo/rollback**: Once `commit-editing-transaction` is called, changes are permanent. There is no revert command. If the user dislikes an edit, the only options are: (a) manually revert in the Canva editor, or (b) regenerate the design from scratch. Warn the user before committing when they are unsure. **Confirm explicitly with the user before committing** — users often ask to "change color X to Y" and later realize they wanted the original back. Show the preview thumbnail and ask "Kaydedeyim mi?" before calling commit.
- **AI generation does not reproduce exact designs**: `generate-design` creates new compositions each time — even with identical queries, results differ. Do not promise to recreate an existing design exactly; offer to generate a similar one and let the user pick.
- **Decorative shape colors**: Shapes (e.g. accent boxes) in generated designs are often not exposed as editable fills. They cannot be recolored via API. If the user wants different shape colors, they must edit manually in Canva, or specify the desired colors in the `generate-design` query and hope the AI uses them.

## Quirks
- `SEARCH_DESIGNS` returns designs across ALL folders; it is not folder-scoped. To know which folder a design lives in, check folder listings.
- Pagination via `continuation` token; pass it back to get next page.
- Many designs have no title (null) — rely on design_id / edit_url.
- Editing requires `start-editing-transaction` (transactional); prefer it over GET_DESIGN_CONTENT when the user wants to change content.
- `GET_DESIGN_CONTENT` does NOT work on sheets.
