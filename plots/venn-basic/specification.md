# venn-basic: Venn Diagram

## Description

A Venn diagram shows how two or three sets overlap. Each circle is a set, each region where circles overlap holds the elements those sets share, and the number in a region counts the elements found in exactly that combination. It answers at a glance how much the sets have in common and how much belongs to only one of them. For four or more sets an UpSet plot reads better, and where close counts have to be compared exactly, bars do.

## Applications

- Comparing which features competing products have in common
- Analyzing survey responses where respondents may belong to multiple groups
- Visualizing gene expression overlap in biological research
- Showing how many people take part in one, two or all three of the activities on offer

## Data

- `set_a`, `set_b` (boolean) - which sets the row's count covers; each column's name is that set's label
- `set_c` (boolean, optional) - the third set, for a three-set diagram
- `size` (integer) - the number of elements that belong to all the sets the row flags, whatever other sets they are in (inclusive): the row that flags only A holds the total of A, and the row for A and B also counts the elements in all three; one row per set and per overlap
- Size: 2-3 sets maximum for clarity
- Example: seven rows for three sets (one per set, one per pair and one for all three) or three rows for two sets, with counts as a real tally gives them, uneven and not all round, pairs that share different amounts, and no region below zero; being in one set neither implies nor rules out another, so no set is a subcategory of another

## Notes

- Limit to 2 or 3 circles for visual clarity (more circles become unreadable)
- Circle areas follow the set sizes, and the whole area two circles share, the middle included, follows the number of elements the two sets share, as far as circles permit; with three circles the middle region itself usually only comes close to its count
- Display the exclusive count (or percentage) of each region, worked out from the inclusive sizes in the data, where the row for A alone holds all of A and the row for A and B also counts the elements in all three sets
- A set's total can stand next to its name, since each number inside the circles counts only its own region
- Say in a few words what the numbers count, for example in the title, a subtitle or a caption, where the data tells it and the set names don't; how many the circles hold altogether can stand there too, and has to where the regions show percentages only
- Where a region is too small for a readable number, the number stands just outside the circles with a thin line to the region; an empty region shows a 0, or is not drawn
- Use distinct colors with transparency to show overlapping areas clearly
- Ensure text labels are readable against all background colors

## What a good version looks like

- A good version shows: two or three overlapping circles, one per set, each named in or beside its circle rather than in a separate legend, with a region of its own for every combination that holds elements, two sets or all three.
- A good version shows: the exclusive count or percentage of each region, as the Notes ask, derived correctly from the inclusive sizes in the data and placed inside the region it belongs to, or just outside the circles with a thin line to it where the region is too small.
- A good version shows: circle areas that follow the set sizes, and for every pair a whole overlap, the middle included, that takes about the same share of each of the two circles as the shared elements are of that set. How far two circles overlap is data; which one stands left, right or above is layout.
- A good version shows: one distinct translucent color per circle, as the Notes ask, so each overlap reads as a blend and the edge of every circle can be followed all the way round, as a line or as a change of color, and region text readable against every fill in both themes.
- A good version shows: the basic variant's circles, set names and region counts or percentages, a few words on what is counted and, where wanted, totals, as the Notes say: no further set, highlighted or outlined focus region, reference lines, callouts with comments, or item names listed inside the regions.
- Expected, not a defect: where every pair's whole overlap fits, single regions larger or smaller than their counts, most visibly the small ones, because three circles rarely match all seven; an empty region with a 0 or not drawn; a thin line to a tiny region; and overlaps in blended hues close to each other.
