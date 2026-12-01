# Control Files

## Contents

- General rules
- Demand lock
- Asset manifest
- Visual lock
- Background manifest
- Project control

## General rules

- Use UTF-8 JSON.
- Treat IDs as stable; do not reuse an ID for a different file or product state.
- Store absolute or project-relative paths. Resolve project-relative paths against the project directory.
- Record SHA-256 for every file entering product identity or background QA.
- Do not hand-edit hashes. Regenerate them through `project_control.py`.

## Demand lock

`demand-lock.json` defines the requested deliverable and hard constraints:

- audience, page count, canvas, language, and profile;
- background mode, scope, uniqueness, and the optional `background.layout` preset;
- any user-required editability beyond native slide content, such as a replaceable product picture;
- preview requirement and any explicit preview trigger;
- agreed image-only page exceptions;
- page-number policy;
- prohibited colors, labels, and text;
- source-of-truth notes and execution boundary.

Changing a field that affects the visual system must invalidate preview approval. Select `--background-layout full-bleed-scene` whenever the agreed deck design is full-bleed product scenes. This sets fused mode and all-pages scope, requires scene coverage in the framework for all pages including specifications, and forbids image-only text exceptions. The per-page gradient lists in the visual lock apply to mixed designs and do not limit the preset. Older locks without a layout preset retain their existing scope.

Use the existing visual direction and framework fields to record page-specific decisions. `key-pages` permits a mix of scene, product detail, data, and screenshots. Set `use_scene_background` on each new framework row. A true value requires fused mode and a reviewed, mapped scene on that page when sampled or delivered. `all-pages` requires background coverage on every page. A small illustration, inset photo, or screenshot is a foreground asset and does not satisfy a registered background requirement.

## Asset manifest

`asset-manifest.json` records:

- stable `asset_id`;
- file path, role, MIME type, size, and SHA-256;
- product ID/version association;
- authoritative status;
- active/invalid status and reason.

Roles are domain-defined. Common roles include `product-reference`, `accessory`, `packaging`, `payload`, `station`, `logo`, `source-document`, `competitor`, and `background-reference`.

## Visual lock

`visual-lock.json` records:

- domain pack;
- active product ID/version;
- authoritative reference asset IDs;
- product fingerprint;
- identity constraints and approval status;
- brand colors, typography, layout, image treatment, and prohibited visual elements.

When a page uses a dark-to-transparent text overlay, `image_treatment.overlay_gradient` may declare its mode, direction, page numbers, terminal opacity, full-slide transparent edge hold, and segmented-mask prohibition. Changing this declaration is a visual-system change and invalidates preview approval.

The product fingerprint is calculated from the approved reference file hashes and product identity. A fingerprint change invalidates old approvals. Restoring an earlier product version reactivates its verified reference assets, while fused backgrounds and approvals are reviewed for the new change.

## Background manifest

Each `background-manifest.json` row binds one image to:

- page number and page purpose;
- scene, task stage, composition, and safe area;
- product ID/version/fingerprint;
- file SHA-256 and perceptual hashes;
- uniqueness and product-consistency status;
- active/invalid status and invalidation reasons.

When uniqueness is required, one active background may map to only one page.

## Deck framework

`deck-framework.json` is the approved page contract between the demand/product locks and visual production. It stores the complete page roster, each page's main title, subtitle where applicable, page task, spoken narration, on-slide supporting copy, visual direction, pending page reviews, approval fingerprints, and invalidation history.

It is not a visual style file and does not replace `visual-lock.json`. It defines what each page must communicate; `visual-lock.json` defines the common visual system.

## Project control

`project-control.json` stores workflow state, latest deck, changed pages, lock hashes, preview approval fingerprints, QA results, and invalidation history.

It is an index and state record, not a replacement for the four authoritative lock files or the approved deck framework.

Final QA stores the PPTX and page-review fingerprints. Delivery records the exact checked file as the latest delivered deck. A historical delivery can be read as before. Record a new passing final QA before handing it off again.
