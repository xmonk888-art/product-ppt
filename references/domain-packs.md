# Domain Packs

## Contents

- Selection
- Generic pack
- Shared narrative roles
- Adding a pack

## Selection

Select the closest primary category during project initialization. Load only the corresponding domain reference for content planning and product-identity review.

Available IDs:

- `generic`
- `uav`
- `smartphone`
- `medical-device`
- `vehicle`
- `industrial-equipment`
- `software-saas`

## Generic pack

Lock at least:

- product type and intended use;
- silhouette and proportions;
- visible modules, controls, interfaces, and accessories;
- colors, materials, finishes, labels, and logos;
- approved combinations and prohibited variants;
- supported facts, parameters, qualifiers, and evidence.

Recommended narrative:

```text
need -> product -> key design -> technology -> evidence -> workflow -> scenarios -> comparison -> delivery -> closing
```

## Shared narrative roles

- cover/positioning;
- customer problem;
- product reveal;
- key specifications;
- design or architecture;
- workflow;
- scenario proof;
- reliability/compliance;
- comparison;
- service and delivery;
- close/call to action.

## Adding a pack

Add one directly linked `references/domain-<id>.md` file. Define:

1. product identity dimensions;
2. asset roles;
3. parameter integrity rules;
4. narrative blueprint;
5. visual-scene constraints;
6. domain-specific QA failures.

Do not duplicate the generic workflow or scripts in a domain pack.
