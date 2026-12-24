# line-supply-demand: Supply and Demand Diagram with Market Equilibrium and Surplus Areas

## Description

A supply and demand diagram shows one market as two curves over quantity, with price on the vertical axis: the demand curve falls and the supply curve rises. They cross at the equilibrium, the one price at which buyers want exactly as much as sellers offer. The shaded areas above and below that price show how much buyers and sellers gain from the trade, the consumer surplus and the producer surplus. Economics teachers, policy analysts and journalists use it to explain where a price comes from and who benefits from it.

## Applications

- Teaching how a market price forms in an introductory economics course
- Showing how a poor harvest or a new competitor moves the price and the quantity of a farm product
- Explaining in a policy paper how a market for rental housing or recycled paper reaches its price

## Data

- `curve` (string) - the curve a row belongs to: Demand, Supply, and optionally one shifted curve, for example Supply after a poor harvest
- `quantity` (numeric) - position on the horizontal axis, for example 30 (thousand tonnes per month)
- `price` (numeric) - price of the curve at this quantity, for example 40 (dollars per tonne)
- Size: 2 or 3 curves with 50 to 200 rows each, all on the same quantities and starting at quantity 0
- Example: a sugar beet market with demand P = 100 − 2Q and supply P = 10 + Q for Q from 0 to 50 thousand tonnes per month, and optionally the supply after a poor harvest, P = 25 + Q
- The equilibrium and the two surplus areas are calculated from the curves and are not columns

## Notes

- Price is on the vertical axis and quantity on the horizontal axis, the convention in economics. Both axes start at zero and their titles name the unit, for example "Quantity (thousand tonnes per month)" and "Price (dollars per tonne)"
- The title, a subtitle or an axis title names the good or service that is traded, so that the cause of a shift makes sense
- Demand falls and supply rises over the whole drawn range. Demand starts above supply at quantity 0 and ends below it, so the two cross exactly once. Straight and gently curved lines are both right, as long as demand meets the price axis at a finite price and never falls below zero, and supply starts at a price of zero or more, so that both areas close at the price axis
- The equilibrium is computed from the data as the crossing of the drawn curves (interpolated between rows where it falls between two quantities), never typed in. Its marker sits exactly on that crossing, drawn opaque on top of the curves, and two dashed guides run from it straight down to the quantity axis and straight left to the price axis and end there. The equilibrium price and quantity are written with their units next to the marker, along a guide or at its end, or joined to the marker by a leader line
- Consumer surplus fills the area between the demand curve above and the equilibrium price below; producer surplus fills the area between the equilibrium price above and the supply curve below. Both reach from the price axis to the equilibrium quantity and stop there, and they meet along the horizontal price guide without a gap or an overlap
- Each area is named and states its size as an amount of money, computed from the drawn curves (the area between curve and price line, for example with the trapezoidal rule) and written in the unit that follows from the two axes: thousand tonnes per month times dollars per tonne gives thousand dollars per month; a large amount may take a larger unit, for example 3.2 million dollars per month instead of 3,200 thousand. Two or three significant digits are enough. The name and the size sit inside the area, or outside it with a leader line pointing into it, in a text color that reads on the fill. The text stays clear of a shifted curve that crosses the area
- Both curves are named directly at one of their ends, either end; a legend may be added but does not replace the end labels. Demand and supply take the first two Imprint colors in either order; consumer surplus takes the color of the demand curve and producer surplus that of the supply curve, as a translucent fill, so color only separates buyers from sellers. The equilibrium marker and the guides may take the neutral ink
- If a shifted curve is drawn, it keeps the color of its original in a lighter or dashed style, is named at its end, and gets its own marker on its crossing with the other original curve. The price and quantity of this second equilibrium stand next to its marker, at its guides or at the end of a leader line, and the two equilibria are easy to tell apart, for example by the name "New equilibrium" or a different marker; dashed guides for it are optional. The shaded areas and their sizes belong to the original equilibrium only
- Hover text, where a version has it, names the curve, equilibrium or area under the pointer and gives its quantity and price, or the area's size, preferably with units
- Check values: demand P = 100 − 2Q and supply P = 10 + Q meet at a quantity of 30 and a price of 40, with a consumer surplus of 900 and a producer surplus of 450 ([source](https://courses.ems.psu.edu/ebf200/book/export/html/266))
- Differs from the existing `line-multi` spec, which compares series and gives crossings and areas no meaning. `depth-order-book` draws cumulative order steps on a price axis with a gap between buyers and sellers, and `campbell-basic` marks crossings without areas
- References: [OpenStax, Principles of Economics 3e, 3.1](https://openstax.org/books/principles-economics-3e/pages/3-1-demand-supply-and-equilibrium-in-markets-for-goods-and-services) (axes and equilibrium) and [3.5](https://openstax.org/books/principles-economics-3e/pages/3-5-demand-supply-and-efficiency) (surplus areas)

## What a good version looks like

- A good version shows: price on the vertical and quantity on the horizontal axis, both from zero with their units, a falling demand curve and a rising supply curve that cross once.
- A good version shows: the equilibrium marker exactly on the drawn crossing, dashed guides from it that end at both axes, and the equilibrium price and quantity written with their units.
- A good version shows: consumer surplus in the demand color between demand curve and price guide, producer surplus in the supply color between price guide and supply curve, both from the price axis to the equilibrium quantity and meeting along the guide.
- A good version shows: each area named with its money value in the unit that follows from the two axes, or a larger one, matching the area drawn, and each curve named directly at one of its ends.
- A good version shows: where a shifted curve is drawn, its original's color in a lighter or dashed style, its own marked equilibrium with price and quantity, and no shading of its own.
- Expected, not a defect: the two shaded areas narrowing to a point at the equilibrium, an unshaded plot area right of the equilibrium quantity, and guides or a shifted curve crossing a shaded area.
