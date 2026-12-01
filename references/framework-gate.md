# Deck Framework Approval Gate

## Purpose

The framework gate confirms what every slide must communicate before visual production begins. It is the first approval gate. The real three-slide visual preview is the second approval gate.

## Write the product introduction and slide copy

Use the authoritative materials for the product and configuration being presented. Start with its positioning, intended audience need or use where documented, and a few source-backed differentiators or design choices. Explain what those facts mean for the audience when the source supports that connection. Draw on the product's own documented structure, workflow, application, or evidence. Avoid generic sales language, assumed uses, undocumented outcomes, and claims carried over from another model. Keep missing evidence in work records and put required test conditions or qualifiers next to the affected claim on the slide.

For a launch or product-introduction deck, place this introduction close to the opening, before dense specifications. It can be a dedicated slide or part of the opening when the page budget and audience justify it. The later feature and specification slides should answer questions raised by the introduction. Read the draft in playback order and check that each main title states the point, the subtitle explains or qualifies it, the support adds evidence or detail, and the narration explains the page in words a presenter can speak. Use the shortest suitable form for cover, divider, and closing slides.

For example, an industrial equipment introduction can explain the product's documented place in a workflow before rating tables. A software introduction can name a supported user task and summarize how the product handles it before showing feature screens. Use each product's source material to decide what actually belongs on the page.

## Framework page fields

In a new `deck-framework.json` draft, write the following fields for each page. Existing frameworks without `subtitle` remain valid.

| Field | Meaning |
|---|---|
| `page` | Sequential page number, beginning at 1 |
| `title` | Main title as it will appear on the slide. One number can be the title when its meaning is made explicit nearby. |
| `subtitle` | Actual audience-facing second line. Use `""` when a second line would duplicate the title or clutter the slide. |
| `page_task` | The single communication job of the slide |
| `narration` | One or two concise sentences the presenter can say aloud, with explanation or a transition where useful. |
| `core_content` | Non-empty list of the intended on-slide wording, labels, and supporting data. Preserve necessary units, conditions, and qualifiers. |
| `use_scene_background` | Boolean on every new page. True requires the product in its usage or installation context as the main background (a faithful task view for software). In the visual direction specify the setting, activity, product version and evidence. For false, explain the alternative visual by page task. |
| `visual_direction` | Visual treatment and why it serves the page task, including any required scene/asset, placement or text-safe area, and key editable objects |

For new or materially redesigned pages, establish the scene before composition when the audience needs to understand where or how the product is used. Identify the environment and depicted activity, the approved product or UI version, and what the visual must make clear. A source photo or reference-guided integrated render can supply the scene. Record the reason for a studio view, independent product layer, plain canvas, or screenshot layout when the page's purpose calls for that treatment. If any page requires a use-scene background, lock `fused-environment` with `key-pages` (or `all-pages` when required throughout). Call out pages that require a registered background so the same list can be used for coverage review at preview and final QA. With the [full-bleed scene preset](overlay-gradients.md#full-bleed-scene-layout), every framework row, including specifications, must declare `use_scene_background: true` and describe the one continuous scene, gradient direction, and editable text. Small local edits and approved legacy pages keep their existing visual decisions unless the requested work changes them.

Examples of usable directions:

- Aircraft field-introduction page: approved aircraft shown in an open survey site in one image, with the model name and application caption editable.
- Equipment service-access page: approved close-up of an access panel, with editable labels. Use a line-integration scene for a page explaining the machine's role in production.
- Software workflow page: current approved screenshots for the relevant steps, with native step labels and annotations. A comparison page can use a native table on a plain canvas.

Example authoring file:

```json
{
  "communication_job": "Show operations managers how a documented order-review workflow works",
  "narrative_arc": "Product -> user task -> workflow -> evidence",
  "pages": [
    {
      "page": 1,
      "use_scene_background": true,
      "title": "Review submitted orders in one queue",
      "subtitle": "See order details and review status together",
      "page_task": "Explain who uses the review queue and what they can see",
      "narration": "The operations team opens the review queue to see submitted orders. Select an order to check its details and current status.",
      "core_content": ["Submitted orders", "Order details", "Review status"],
      "visual_direction": "Use the approved release screenshot of the queue and details panel. Keep the title, subtitle, and three callout labels editable."
    }
  ]
}
```

Do not put internal production explanations, prompt notes, or designer annotations into customer-facing slide copy.

## Commands

After demand, sources, product identity, and page count are locked, import the framework:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/run.ps1 project set-framework <project> --file <framework-draft.json>
```

Record explicit user approval:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/run.ps1 project framework <project> --status approved --note "User approved complete framework"
```

After a local text revision, approve only the reviewed pages:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/run.ps1 project framework <project> --status approved --pages 4,7 --note "User reapproved pages 4 and 7"
```

Partial approval is valid only after all pending pages have been approved. Until then, background registration, preview production, and final delivery remain blocked.

## Invalidation rules

| Change | Framework effect | Preview effect | Background effect |
|---|---|---|---|
| Audience, deliverable, product, page count, canvas, or background strategy | invalidate full framework | invalidate | affected set or all dependent assets |
| Page number, order, title, page task, or visual direction | reapprove affected structure | invalidate | invalidate affected page backgrounds |
| Subtitle, narration, or core-content correction with the same visual direction | reapprove changed pages | keep visual preview | keep backgrounds |
| Palette or font only | keep framework | invalidate visual preview | invalidate only when baked into images |

Product reference changes invalidate the framework, preview, and dependent fused backgrounds because the page claims and visual plan may no longer match the active product.

## QA contract

Final QA fails when:

- the framework is missing, invalid, rejected, or not fully approved;
- page count differs from `demand-lock.json`;
- page numbering is not sequential;
- any required page field is empty;
- the approved framework hash no longer matches its content, demand scope, or product fingerprint;
- any page remains pending review.

Projects created before this gate are loaded as `legacy-exempt`. The exemption ends when a framework-affecting demand or product change occurs.
