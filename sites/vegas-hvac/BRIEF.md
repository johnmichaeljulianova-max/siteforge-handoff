# Task: three SVG technical diagrams for an HVAC lead-gen site

Write THREE standalone SVG files. No raster, no photos, no people. Clean flat line-art
with labels. They must be technically CORRECT — a working HVAC contractor will look at
these, and a wrong diagram destroys trust worse than no diagram.

Palette: ink #16202b, muted #5b6a78, line #e2e8f0, primary #0b4f6c, accent #e07a3f, bg #fff
Font: system-ui, sans-serif. viewBox 0 0 720 420 (or similar). Accessible: <title> + role="img".

## 1. `check-first.svg` — "Three things to check before you call anyone"
A 3-panel horizontal strip:
  - Thermostat: wall unit, display showing COOL mode + a setpoint. Caption: "Is it actually calling for cool?"
  - Breaker panel: a panel with one breaker tripped to the middle position. Caption: "Has the breaker tripped?"
  - Air filter: a pleated filter, one clean, one visibly clogged. Caption: "Is the filter choked?"

## 2. `condenser-parts.svg` — "What usually fails on an outdoor unit"
Cutaway/exploded view of a residential split-system OUTDOOR CONDENSER unit, labelled:
  - fan motor (top, horizontal discharge fan)
  - run capacitor (the cylindrical can — the single most common failure)
  - contactor (the relay)
  - compressor (bottom centre)
  - condenser coil (the finned wrap around the cabinet)
  - service valves / line set
Label the capacitor and contactor as the common, cheap failures — that is the honest point:
a failure is more often a $-part than a dead machine.

## 3. `r22-vs-r410a.svg` — "Which refrigerant does your system use?"
Side-by-side comparison:
  - R-22: no US production or import since 2020 (EPA). Service only from reclaimed stock. Price rises.
  - R-410A: current-generation. Not affected by the R-22 phaseout.
  Show the decision: "If yours is R-22 and needs an annual recharge, price the replacement too."
  Note the nameplate/data plate on the unit is where the refrigerant type is printed.

Write the three files to the current directory. Nothing else.
