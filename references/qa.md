# Product PPT QA

## Contents

- Automated checks
- Blocking rules
- Visual checks
- Strict mode
- Known limits

## Automated checks

`qa_all.py` orchestrates:

- lock-file existence and schema checks;
- lock hash synchronization;
- preview approval and fingerprint validity;
- deck-framework completeness, approval, page count, pending reviews, and fingerprint validity;
- source/background file existence and SHA-256 validation;
- active product-version consistency;
- exact duplicate and perceptual near-duplicate backgrounds;
- PPTX package validity, slide count, canvas, text, colors, page-number fields, and external links;
- PPT slide-to-background mapping by embedded media hash or perceptual match;
- detection of invalid/stale backgrounds embedded in the final deck;
- product-consistency and uniqueness approval status.
- native overlay-gradient structure on optional pages declared in `visual-lock.json`;
- for `full-bleed-scene`, every reviewed page must have one mapped edge-to-edge scene, no broad flat raster bands or large hard-edged fill panels, one full-slide native single-color fade with opacity decreasing to zero before the far edge, and native text above it.

Normalize package relationship targets before media lookup so PPTX files emitted by different compliant producers, including targets serialized with a leading slash, map to the same `ppt/media/*` package part.

For preview QA, map slides in playback order to the ordered logical sample pages. Use that mapping for background and gradient checks. Final QA uses the complete page roster in the presentation's actual playback order.

## Blocking rules

Fail final QA when:

- the final PPTX or its complete page review is missing, incomplete, or stale;
- a page requiring editability has no native text, table, or chart;
- a required preview is not approved or is invalidated;
- the deck framework is missing, incomplete, unapproved, stale, or still has pending page reviews;
- an authoritative asset or active background is missing or its hash changed;
- an active fused background uses a stale product fingerprint;
- unique backgrounds contain an exact or perceptual duplicate;
- a required background is not mapped to the correct PPT slide;
- prohibited text, color, page number, or external relationship is found;
- product-consistency approval is missing for a required fused background.

## Visual checks

Render the exact final PPTX with PowerPoint or an appropriate compatible renderer. Inspect every slide at readable size and use a contact sheet to check the deck's rhythm. Check:

- geometry, material, labels, and visible product details;
- scene or other visual treatment agrees with the approved page task and `visual_direction`, including the software version when a page shows product UI;
- every page identified as requiring a registered background in the framework has the correct active manifest entry and background on the slide, including when the project uses `key-pages`;
- text-safe areas;
- lighting and shadow logic;
- overall narrative rhythm and adjacent-page similarity;
- cover and anchor-page hierarchy, including near-touches between important elements, product clearance at the canvas edge or deliberate crop, and visibility of any context the page needs. Apply the rendered composition check in `preview-and-backgrounds.md`;
- overflow, clipping, overlap, and unreadable text;
- editable titles, parameters, tables, and charts where applicable, including when small native objects sit over flattened content;
- absence of stray production notes, edit hints, AI labels, and redundant source footnotes on formal pages. Keep provenance and production notes in speaker notes or the work record. Preserve necessary units, test conditions, and scope qualifications;
- overlay-gradient banding, hard seams, lingering haze over the product, and insufficient text contrast.

Record reviewed pages in `reports/slide-review.json` (or pass `--review <file>`). Generate SHA-256 values from the exact deck and individual rendered PNG/JPEG files. Use paths relative to the project directory or absolute paths. Enter one row per page in playback order, with distinct image files. Mark `passed` only after inspecting that render and checking its editable objects.

```json
{
  "pptx_sha256": "<SHA-256 of final PPTX>",
  "renderer": "Microsoft PowerPoint",
  "pages": [
    {
      "page": 1,
      "image": "previews/page-001.png",
      "sha256": "<SHA-256 of page-001.png>",
      "visual_status": "passed",
      "editable_status": "passed"
    }
  ]
}
```

For intentionally image-only pages, record agreed exceptions using `project set-demand <project> --image-only-page <page>` (repeat for each page). Review the render and set its `editable_status` to `image-only-approved`. Use `--clear-image-only-pages` to clear exceptions. Raster product and environment backgrounds with native content over them remain valid.

For `full-bleed-scene`, use `reports/preview-slide-review.json` before the preview can enter `awaiting-approval` or `approved`. Use the same schema for the final `reports/slide-review.json`. Preview entries use the actual logical page numbers in sample order, such as `[1, 4, 5]`, and the exact preview images. In addition to the fields above, set `full_bleed_scene_status` and `gradient_status` to `passed` only after inspection, and include a `scene_observation` for each page identifying the visible product/use setting and how the fade and text relate to it. This includes the specifications page. Set `editable_status` to `passed` after confirming values, units, labels, and other substantive copy are native. A white studio scene, color split, visible seam, or flattened data blocks the review. Record the observed issue and fix it before setting the status to passed.

Final QA requires the PPTX and review regardless of strictness. A passing report records file, review, and project fingerprints. At handoff, run `project deliver <project> --pptx <deck>` to record the delivered version.

## Strict mode

Use `--strict` for premium/final delivery. Optional dependency skips become failures and all required review statuses must be `passed`.

Use non-strict mode for early iteration, where skipped visual checks may remain warnings.

## Known limits

- Perceptual hashes can detect many crops, mirrors, and tonal variants but cannot prove semantic scene uniqueness.
- Package inspection detects missing native objects. Confirm that renders came from the stated deck and inspect the actual editable titles, parameters, and other content. A file hash cannot establish visual correctness or renderer equivalence.
- A structural pass alone cannot establish that an image serves the page task, that a registered use-scene image visibly shows the required product in its operating context, or that a table is editable just because another object on the page contains editable text. Verify these against the approved framework and record the review.
- Automated checks cannot prove exact physical product geometry in a generative image.
- Broad flat-band detection catches nearly uniform raster margins. More complex seams, visually solid zones, use context, and readability require inspection of the actual rendered pages. Gradient XML shows the construction and stops, while the render shows where the fade appears to end.
- Use 3D renders, masks, or controlled compositing when exact identity is mandatory.
