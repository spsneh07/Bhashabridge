# Limiting Reactant Educator Review Packet (`Phase 5D.2B`)

**Status:** Pending qualified educator review · **Activation:** Dev/test-only (`BRIDGE_ENABLE_LIMITING_REACTANT=1` + `BRIDGE_ENV=development|test`). Disabled in staging/production.

## 1. Source Text (`CANDIDATE_DEMOS["limiting_reactant"]`)

> Limiting reactant and stoichiometry
> In a balanced chemical equation, stoichiometric coefficients show the mole ratio in which reactants combine. To find the limiting reactant when two reactants are given in moles (mol), divide each reactant's available moles by its stoichiometric coefficient: moles / coefficient. The reactant with the smaller ratio runs out first and is called the limiting reactant; it determines the maximum amount of product formed. The other reactant is the excess reactant. If both ratios are exactly equal, neither reactant is in excess and both are consumed completely (an exact stoichiometric tie).
> For example, in 2H2 + O2 → 2H2O, with 3 mol H2 and 2 mol O2, H2 gives 3 / 2 = 1.5 and O2 gives 2 / 1 = 2, so H2 is the limiting reactant even though more moles of H2 are present. Comparing raw mole counts without dividing by coefficients gives an incorrect answer. Mass in grams cannot be compared directly as moles without molar mass.

## 2. All 16 Balanced Reaction Scenarios & Independently Derived Solutions

| # | Label | Balanced Equation | Reactant A (mol / coeff) | Reactant B (mol / coeff) | Limiting Reactant |
|---:|---|---|---|---|---|
| 1 | Reaction A | `2H2 + O2 → 2H2O` | H2: `3 / 2 = 1.5` | O2: `2 / 1 = 2` | **H2** |
| 2 | Reaction B | `2H2 + O2 → 2H2O` | H2: `5 / 2 = 2.5` | O2: `2 / 1 = 2` | **O2** |
| 3 | Reaction C | `2H2 + O2 → 2H2O` | H2: `4 / 2 = 2` | O2: `2 / 1 = 2` | **Exact tie** |
| 4 | Reaction D | `N2 + 3H2 → 2NH3` | N2: `2 / 1 = 2` | H2: `4.5 / 3 = 1.5` | **H2** |
| 5 | Reaction E | `N2 + 3H2 → 2NH3` | N2: `1 / 1 = 1` | H2: `5 / 3 ≈ 1.67` | **N2** |
| 6 | Reaction F | `N2 + 3H2 → 2NH3` | N2: `2 / 1 = 2` | H2: `6 / 3 = 2` | **Exact tie** |
| 7 | Reaction G | `2Na + Cl2 → 2NaCl` | Na: `3 / 2 = 1.5` | Cl2: `3 / 1 = 3` | **Na** |
| 8 | Reaction H | `2Na + Cl2 → 2NaCl` | Na: `7 / 2 = 3.5` | Cl2: `2.5 / 1 = 2.5` | **Cl2** |
| 9 | Reaction J | `CH4 + 2O2 → CO2 + 2H2O` | CH4: `3 / 1 = 3` | O2: `5 / 2 = 2.5` | **O2** |
| 10 | Reaction K | `CH4 + 2O2 → CO2 + 2H2O` | CH4: `1.5 / 1 = 1.5` | O2: `4 / 2 = 2` | **CH4** |
| 11 | Reaction L | `2CO + O2 → 2CO2` | CO: `7 / 2 = 3.5` | O2: `4 / 1 = 4` | **CO** |
| 12 | Reaction M | `2CO + O2 → 2CO2` | CO: `6 / 2 = 3` | O2: `3 / 1 = 3` | **Exact tie** |
| 13 | Reaction N | `2Mg + O2 → 2MgO` | Mg: `3 / 2 = 1.5` | O2: `2.5 / 1 = 2.5` | **Mg** |
| 14 | Reaction P | `4Fe + 3O2 → 2Fe2O3` | Fe: `5 / 4 = 1.25` | O2: `4.5 / 3 = 1.5` | **Fe** |
| 15 | Reaction Q | `4Fe + 3O2 → 2Fe2O3` | Fe: `8 / 4 = 2` | O2: `4.5 / 3 = 1.5` | **O2** |
| 16 | Reaction R | `2SO2 + O2 → 2SO3` | SO2: `2.5 / 2 = 1.25` | O2: `2 / 1 = 2` | **SO2** |

## 3. Canonical Misconceptions & Verified Aliases

| Canonical ID | Verified Aliases | Learner-facing Meaning |
|---|---|---|
| `smaller_moles_only` | `smaller_amount_only`, `ignored_coefficient`, `mass_not_moles` | Picked the reactant with fewer raw moles without dividing by stoichiometric coefficient. |
| `larger_amount_excess_only` | *(none)* | Picked the reactant in excess as the limiting reactant. |

## 4. English Terminology Item & Localization

- **Target term:** `limiting reactant` (accepted variant: `limiting reagent`).
- **Prompt:** *"Which term describes the reactant that is completely consumed first and limits product formed? A) excess reactant B) limiting reactant C) catalyst"*
- **Languages:** EN, Devanagari Hindi (`hi`), and Romanized Hinglish (`hinglish`) covered for assessment, clarification, `TermBridge`, `PersonaClass` (`story`, `visual`, `steps`), `StoichiometryDiagram`, `Insights`, and 3-page `BridgeReport`.
- **Sign-off status:** All checks in Phase 5D.2B are offline technical checks, **not** qualified educator approval or proof of educational efficacy.
