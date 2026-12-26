# bifurcation-basic: Bifurcation Diagram for Dynamical Systems

## Description

A bifurcation diagram shows how the steady-state behavior of a dynamical system changes as a control parameter varies. By plotting the long-term values of a state variable against a continuously varied parameter, it reveals transitions from stable fixed points through period-doubling cascades to chaotic regimes. The classic example is the logistic map, where the route to chaos is clearly visible as the growth rate parameter increases.

## Applications

- Studying the onset of chaos through period-doubling cascades in nonlinear dynamical systems
- Analyzing population dynamics and carrying capacity transitions in ecology
- Understanding period-doubling routes and mode-locking in laser physics
- Teaching nonlinear dynamics and chaos theory with the logistic map as a canonical example

## Data

- `parameter` (numeric) — Bifurcation parameter (e.g., r in the logistic map), typically ranging from 2.5 to 4.0
- `state` (numeric) — Steady-state or periodic orbit values of the iterated variable after transients are discarded
- Size: 100,000+ points (many state values per parameter value, sampled after discarding transient iterations)
- Example: Logistic map x(n+1) = r * x(n) * (1 - x(n)), iterating for each r value and recording the last N states

## Notes

- Use very small, translucent points (about 1px) to create a density-based visualization, with size and transparency chosen so that the chaotic region stays clearly visible in the light and the dark theme, also when the picture is shown small
- Show the full period-doubling cascade from period-1 through period-2, period-4, etc., leading into chaos
- Use the logistic map x(n+1) = r * x(n) * (1 - x(n)) as the default example system
- Label key bifurcation points where period-doubling occurs (e.g., r ~ 3.0, 3.449, 3.544)
- For each parameter value, discard enough initial iterations for the orbit to settle (e.g., first 1,000, as it settles slowly close to each split) and plot the subsequent values (e.g., next 100)
- For the logistic map, the parameter axis should span at least 2.5 to 4.0 to capture the full route from stability to chaos

## What a good version looks like

- A good version shows: the long-term state values against the control parameter, many per parameter value and each at its own value, on a parameter axis that covers the whole route from stability to chaos, for the logistic map the range from 2.5 to 4.0, as the Notes ask.
- A good version shows: very small, translucent points, as the Notes ask, or an equivalent density rendering, so the stable branches read as thin lines and the chaotic region as a texture of denser and sparser bands that is clearly visible in both themes and not a solid block.
- A good version shows: the full period-doubling cascade, as the Notes ask: one branch that splits into two, then into four, then into ever closer splits that run into chaos, with no transient points smeared between the branches.
- A good version shows: the key bifurcation points where the period doubles labeled at their parameter values, as the Notes ask, each label tied to its split by position or by a thin marker line.
- A good version shows: the basic variant's single diagram of one system: besides the bifurcation-point labels the Notes ask for and thin marker lines at those points, no other reference or mean lines, highlighted regions or bands, further callouts, second system, added panel or inset zoom.
- Expected, not a defect: a dense point cloud filling the chaotic region, nearly empty vertical stripes where periodic windows interrupt the chaos, denser curves running through the cloud, branches that blur close to each split, and a long single line before the first split.
