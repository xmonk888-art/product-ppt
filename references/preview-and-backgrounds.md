# Preview Approval and Background Production

## Contents

- Choose the sample by review purpose
- Review anchor-page composition
- Approval storage
- Approval invalidation
- Background planning
- Bounded parallel production
- Acceptance

## Prerequisite

Generate and register production backgrounds and build the formal sample after `deck-framework.json` is fully approved. The framework gate confirms content and page purpose. The formal preview confirms the visual system. If the user requests exploratory sketches during framework review, limit them to the requested pages, label them as concept work, and leave the production approval records intact.

## Choose the sample by review purpose

- **Narrative sequence:** choose the consecutive pages needed to assess the transition the user is reviewing, such as reveal, product introduction, and first feature, or three adjacent steps of a software workflow. Read the rendered pages and narration in order. Check that each page adds a distinct point and supplies the context needed for the next one. Tell the user which sequence the sample exercises.
- **Visual system:** choose actual content that exercises different information densities and image treatments. Include a representative in-context or UI/workflow page if this treatment is central to the deck. With the full-bleed scene preset, select a specifications page as the dense sample if the deck contains one. For a three-page sample, cover the following roles:

1. `anchor`: cover or product introduction;
2. `dense`: parameter, architecture, evidence, or comparison. Use the real data density and the intended reading task. A launch specification sample tests whether the lead numbers and adjacent units are seen first; a lookup sample tests exact comparison and scanning;
3. `breathing`: scenario, workflow, fused environment, or closing.

A single sample can serve both purposes when the consecutive pages also cover the needed visual-system roles and are the exact sample reviewed for formal approval. Use the existing approval for that sample version. Record the objective and ordered logical pages in the work record. For a one- or two-page project requiring formal preview, use every page.

For `fused-environment` with `all-pages` scope, register an active background for each formal sample page, including the dense page. Preview QA and preview approval require those mappings.

### Review the rendered sample against the framework

Inspect each physical slide against its logical page's approved `visual_direction`. Record the result with the sample review:

- **Purpose and scene:** the intended use, environment, scale, and relationship to other equipment are readable where planned. A data page may stay plain if the framework calls for it. An approved product-in-context page with a studio render, wrong environment, or visibly pasted product fails this check.
- **Identity and evidence:** the correct product or software version is shown, with the relevant geometry, modules, visible controls, configuration, or UI intact. Illustrations and mock data cannot stand as proof of actual tests, installations, or results.
- **Editability and readability:** inspect or select the native titles, data, tables/charts, labels, and annotations required by the page. One editable title over a flattened table does not pass. Product scenes, photos, and captured UI may stay raster. Verify the rendered text is readable and does not obscure the product or evidence.
- **Information hierarchy:** inspect at presentation scale. Headline metrics should lead the eye, with their labels, units, and material conditions readable nearby. Secondary groups should be easy to scan by spacing and alignment. Reject table-like dividers or hard-edged information panels when the approved direction calls for an open presentation layout. Check the gradient in the exact rendered PPTX and confirm it supports text without dulling the product.
- **Coverage and placement:** for `key-pages`, compare the sampled logical pages against the framework's required-background list and confirm every required scene has an active manifest entry embedded on the correct slide. The checker requires active, product-reviewed background registrations for each marked logical page in the preview or final deck and matches the embedded image on that page. Review the render as well: identify the product, the use setting and what shows its relation to the task. A registered but visually unrelated photo fails. Record the logical page, planned scene, observed scene and verdict. Treat small inset images as foreground assets. For exploratory work, use a provisional mapping to check the actual PPTX without recording formal approvals.

With `full-bleed-scene`, apply the three-layer layout to all sampled pages. Before entering `awaiting-approval`, record one actual-render review per sampled logical page in `reports/preview-slide-review.json`. See [QA](qa.md#visual-checks) for the required fields and their link to the exact PPTX and PNG/JPEG images. Reject white studio backgrounds, baked-in color splits, solid overlay panels, and parameter text baked into an image.

Correct any failed item and rerender the affected sample before presenting it for the existing approval. When the fix changes an approved scene or visual direction, follow the framework's change rules.

Deliver the formal sample PPTX, one PNG or JPEG render per slide in playback order, and a contact sheet. Inspect the renders against the corresponding sample slides. Label the review purpose and wait for explicit approval.

## Review anchor-page composition

Before composing a cover or reveal slide, state the intended first read, whether the product should be seen whole or intentionally cropped, and which parts of the scene should remain visible. Reserve room for the actual title and subtitle. Set subject scale from this intent, the product shape, and the canvas.

Review the PowerPoint render at presentation scale and as a small preview:

- Check that the image and title lead the eye in the intended order. Inspect the closest gap from the title block to the main silhouette and check the clearance of important edges, such as a projection, corner, or device bezel. An unintended near-touch can make the page feel crowded even with technically readable type and no actual overlap.
- Check that meaningful environment and depth remain visible where the context is part of the message. For an agreed close-up or crop, check that the composition still makes the intended feature clear and the crop reads as deliberate.
- If the result feels crowded, identify the specific pressure point in the review. Adjust framing, subject scale or position, or title placement to restore the intended hierarchy. Compare the new PowerPoint render with the previous one. Use measured occupancy or margins when it helps compare versions. Choose the balance for the particular page.

## Approval storage

An approved preview records:

- preview deck and page images;
- ordered project page numbers, PPTX SHA-256, and per-image SHA-256;
- approval time and note;
- demand-lock SHA-256;
- visual-lock SHA-256;
- active product fingerprint.
- approved framework structural fingerprint.

Record the user’s explicit approval of this exact version with a nonempty note. The script checks page range and order, PPTX contents, registered background placement, readable images, canvas ratio, and duplicate sample images. Match each image to the deck visually before recording approval.

## Approval invalidation

Invalidate after a product reference, canvas, master, palette, typography, background mode, page-system, or broad style change. Local text corrections do not invalidate the global preview.

## Background planning

Before generating a scene, define for each page that calls for one:

- purpose and conclusion;
- environment and task stage;
- camera and product position;
- product scale and orientation;
- text safe area;
- time, weather, lighting, and depth;
- elements that must not appear.

Do not generate a random pool and assign images afterward.

## Bounded parallel production

Use parallel background subtasks only when:

- at least six independent images are needed;
- preview is approved and still valid;
- product fingerprint and visual lock are frozen;
- page/background IDs and output names are unique;
- the provider supports bounded concurrency.

Subtasks generate only assigned images. The main task owns manifest changes, product/version decisions, acceptance, PPT assembly, and final QA.

## Acceptance

Reject an image when:

- product geometry or visible identity differs from the reference;
- product version is stale;
- image is a duplicate, crop, mirror, recolor, or near-duplicate;
- generated text, wrong logos, watermarks, weapons, or unapproved equipment appear;
- product and environment lighting do not agree;
- the required safe area is blocked;
- scene does not support the page narrative.

Mark `product_consistency_status` and `uniqueness_status` as `passed` only after review.

For slides using a text-side dark overlay, also reject the rendered page when the gradient shows bands, a hard outer edge, lingering product-side haze, or adjacent rectangle masks. Require a single continuous fade that reaches full transparency before the product-focus zone and remains transparent through the far slide edge. See `overlay-gradients.md`.
