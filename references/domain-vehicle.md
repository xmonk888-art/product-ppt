# Vehicle Domain Pack

Lock body style, proportions, front/rear lighting signatures, grille/intakes, wheel design and size, door count, glasshouse, mirrors/cameras, interior layout, colors, trim, powertrain variant, and badges.

Use separate references for exterior angles, interior, wheels, lighting, colors, charging/fueling, and accessories.

For a premium vehicle launch deck built around full-bleed scene visuals, default to `fused-environment`, scope `all-pages`, and `unique_each_page`. Use official vehicle imagery to establish model, trim, and geometry, and official specifications to support claims. Generate original scenes with the vehicle integrated through camera perspective, lighting, shadows, and tire contact. Treat requests for official product images or data as source requirements and follow the approved background mode or the applicable default. Honor explicit choices about scene reuse, replaceable product layers, or fidelity.

For multiple variants, bind each image to the matching reference set. Give the cover, scenario slide, and dense comparison slide their own scenes in the real preview. Keep the title and table editable and reserve the text side before generation. Use a continuous native gradient that reaches zero opacity before the vehicle. Apply the same per-page scene rule to specification and comparison pages when the scope is all pages.

Check the actual vehicle image against the official trim before accepting a scene. Where exact pixels or geometry are required, use a controlled render or preserve the approved vehicle pixels and integrate them with original environment lighting. Record the chosen approach in the demand and visual locks.

Recommended story:

```text
mobility need -> vehicle reveal -> design -> cabin -> powertrain/range -> safety -> intelligence -> scenarios -> comparison -> ownership/delivery
```

Reject mixed trims, wrong wheels/lights/badges, impossible interior/exterior combinations, unsupported range or charging claims, and stale model-year assets.
