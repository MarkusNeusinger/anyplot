# feynman-basic: Feynman Diagram for Particle Interactions

## Description

A Feynman diagram visualizes interactions between subatomic particles in quantum field theory. Different line styles represent different particle types: straight lines for fermions (electrons, quarks), wavy lines for photons, curly/looped lines for gluons, and dashed lines for scalar bosons (e.g., Higgs). Lines meet at vertices representing interaction points. Invented by Richard Feynman, these diagrams are both a computational tool and a cultural icon of modern physics.

## Applications

- Illustrating electron-positron annihilation producing a photon in a particle physics lecture
- Visualizing quantum electrodynamics (QED) processes such as Compton scattering or pair production
- Documenting Feynman rules and vertex factors in a quantum field theory textbook or reference

## Data

- `particles` (list of dict) - Each particle with fields: `id` (string), `type` (string: fermion|photon|gluon|boson), `label` (string, e.g., "e-", "gamma", "g")
- `vertices` (list of dict) - Interaction points with `id` (string) and `position` (tuple of x, y)
- `propagators` (list of dict) - Connections between vertices: `from_vertex` (string), `to_vertex` (string), `particle_id` (string)
- Size: Typically 2-6 vertices, 3-11 propagators
- Example: Gluon fusion into a Higgs boson that decays into two photons (gg → H → γγ) — two gluon lines entering at two corners of a top-quark triangle, one Higgs line from its third corner to a second top-quark triangle, two photon lines leaving; 6 vertices and 11 lines, all four line types in one diagram

## Notes

- Use distinct line styles: solid/straight for fermions (with arrow for particle direction), wavy for photons, curly/looped for gluons, dashed for scalar bosons
- Arrows on fermion lines indicate particle vs antiparticle flow (convention: particle flows forward in time, antiparticle backward)
- In a closed fermion loop the arrows run around the loop in one direction
- Time axis typically runs left to right; label it if helpful
- Place vertex dots or small circles at interaction points
- Label each propagator with the particle symbol (e-, e+, gamma, g, H, etc.)
- Keep the layout clean and symmetric where possible; Feynman diagrams prioritize clarity over data density

## What a good version looks like

- A good version shows: each propagator in the line style of its particle type, as the Notes ask: fermions as solid straight lines with an arrow, photons as wavy lines, gluons as curly, looped lines and scalar bosons as dashed lines, all four types in the one diagram and distinguishable by shape alone.
- A good version shows: arrows on fermion lines that follow the convention the Notes give, forward in time for particles and backward for antiparticles, or around a closed loop in one direction, so the arrow direction runs unbroken through every vertex.
- A good version shows: a dot or small circle at every interaction point, as the Notes ask, with the lines meeting exactly at it, and every propagator labeled with its particle symbol next to its own line.
- A good version shows: time running in one direction across the diagram, typically left to right as the Notes say, labeled if helpful, with positions schematic: vertices are laid out, not plotted, symmetric where possible, and only which lines meet at which vertex carries meaning.
- A good version shows: the basic variant's standard diagram: besides the line styles, arrows, vertex dots and particle labels the Notes ask for, the time-direction label the Notes allow and a line-style key, no reference lines, highlighted lines or regions, callouts, formulas, second process or data plots alongside.
- Expected, not a defect: no data axes, ticks or grid, positions and line lengths that carry no scale, lines of very different lengths, and empty space around the diagram.
