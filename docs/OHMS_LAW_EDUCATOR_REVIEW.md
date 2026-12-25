# Ohm's Law Educator Review Packet (`Phase 5D.1B`)

**Status:** Pending qualified educator review · **Activation:** Dev/test-only (`BRIDGE_ENABLE_OHMS_LAW=1` + `BRIDGE_ENV=development|test`). Disabled in staging/production.

## 1. Source Text (`CANDIDATE_DEMOS["ohms_law"]`)

> Ohm's law and simple circuits
> At constant temperature, the current through an ohmic resistor is directly proportional to the voltage across it. This relationship is called Ohm's law: V = I × R, where V is voltage in volts (V), I is current in amperes (A), and R is resistance in ohms (Ω). Equivalently, I = V / R and R = V / I.
> For example, a 12 V source across a 4 Ω resistor drives a current of 3 A because 12 / 4 = 3 A. Reversing the voltage polarity reverses the current direction (negative sign). Higher resistance reduces current for the same voltage. Multiplying voltage by resistance instead of dividing gives an incorrect current. Power is measured in watts (W), not amperes. Resistance is the opposition to current flow in ohms.

## 2. All 16 Circuit Scenarios & Authoritative Answer Keys

All scenarios assume constant temperature and ohmic resistance (`V = I × R`).

| # | Label | Voltage (`V`) | Resistance (`Ω`) | Current (`A`) | Requested Unknown | Expected Answer Key |
|---:|---|---:|---:|---:|---|---|
| 1 | Circuit A | 12 | 4 | 3 | `current` | `+3 A` |
| 2 | Circuit B | 18 | 6 | 3 | `current` | `+3 A` |
| 3 | Circuit C | 9 | 2 | 4.5 | `current` | `+4.5 A` |
| 4 | Circuit D | -12 | 4 | -3 | `current` | `-3 A` |
| 5 | Circuit E | 24 | 8 | 3 | `current` | `+3 A` |
| 6 | Circuit F | 15 | 5 | 3 | `current` | `+3 A` |
| 7 | Circuit G | 6 | 4 | 1.5 | `current` | `+1.5 A` |
| 8 | Circuit H | -18 | 6 | -3 | `current` | `-3 A` |
| 9 | Circuit J | 10 | 5 | 2 | `voltage` | `+10 V` |
| 10 | Circuit K | 20 | 4 | 5 | `voltage` | `+20 V` |
| 11 | Circuit L | -12 | 3 | -4 | `voltage` | `-12 V` |
| 12 | Circuit M | 14 | 7 | 2 | `voltage` | `+14 V` |
| 13 | Circuit N | 16 | 4 | 4 | `resistance` | `4 Ω` |
| 14 | Circuit P | 24 | 6 | 4 | `resistance` | `6 Ω` |
| 15 | Circuit Q | 15 | 3 | 5 | `resistance` | `3 Ω` |
| 16 | Circuit R | 30 | 10 | 3 | `resistance` | `10 Ω` |

## 3. Canonical Misconceptions & Accepted Aliases

| Canonical ID | Verified Aliases | Learner-facing Meaning |
|---|---|---|
| `multiplied_vr` | `multiply_voltage_resistance` | Multiplied voltage and resistance instead of dividing to find current (`I = V × R`). |
| `inverted_ratio` | `reversed_ohms_ratio` | Divided resistance by voltage instead of voltage by resistance (`I = R / V`). |

## 4. English Terminology Item

- **Target term:** `Ohm's law` (accepted variants: `Ohm's law`, `Ohms law`, `ohm's law`).
- **Prompt:** *"Which law states that at constant temperature, current through an ohmic resistor is directly proportional to voltage? A) Hooke's law B) Ohm's law C) Conservation of energy"*
- **Note:** All AI-assisted checks in Phase 5D.1B are offline technical checks, **not** qualified educator validation.
