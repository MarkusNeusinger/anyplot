# venn-labeled-items: Chartgeist-Style Venn Diagram with Labeled Items

## Description

An editorial, WIRED "Chartgeist"-style three-circle Venn diagram where pop-culture items — products, apps, foods, trends — are plotted as labeled points inside each zone rather than represented as numeric counts. Three overlapping circles define witty, opinionated categories (e.g., "Overhyped", "Actually Useful", "Secretly Loved"), and each item lives in exactly one of the seven interior regions (or outside all circles). Unlike a classic proportional Venn, the "data" here is categorical set-membership plus a human label, making the plot ideal for commentary, taxonomy, and discussion rather than quantitative analysis.

## Applications

- Editorial and magazine-style cultural commentary on tech, media, food, or sports trends
- Team workshops classifying products, features, or ideas along three subjective traits
- Competitive positioning and taxonomy exercises in marketing decks
- Teaching set theory and Venn intersections with relatable, concrete examples
- Year-in-review or retrospective roundups summarizing a domain's "vibes"

## Data

- `item` (text) - the item's label, rendered at its placement point (e.g., "NFTs", "Sourdough", "TikTok"); one row per item
- `circle_a`, `circle_b`, `circle_c` (boolean) - whether the item belongs to each of the three circles; each column's name is that circle's label, shown outside the circle (e.g., "Overhyped"), and an item in none of them sits outside the circles
- Size: Exactly 3 circles; 10-25 items distributed across the 7 interior zones (plus optional items outside the circles)
- Example: Circles "Overhyped", "Actually Useful", "Secretly Loved"; "NFTs" only in "Overhyped", "Google Maps" only in "Actually Useful", "Board games" in "Actually Useful" and "Secretly Loved", "Sourdough" in all three

## Notes

- Items are products, apps, foods, places, or trends, never a real person or a political party
- Use the standard symmetric three-circle Venn layout with equally sized circles and clear pairwise and triple overlaps
- Apply semi-transparent fills so overlapping regions remain visible through each other
- Place item labels inside their assigned zone without overlapping neighbors; use small point markers or text-only placement
- Render category names outside each circle on its outer side, aligned away from the diagram's center
- Optional witty title/subtitle in a serif editorial font to echo the magazine aesthetic
- Adopt a magazine-print look: generous whitespace, restrained palette, understated gridless background
- When the `outside` zone is used, place those items in the surrounding whitespace clearly separated from the circles
- Layout algorithm should attempt to distribute labels within each zone to minimize collisions; manual offsets may be supplied where the library allows

## What a good version looks like

- A good version shows: three equally sized circles in the standard symmetric layout, as the Notes ask, their centers equally far from each other, with the pairwise and triple overlaps large enough to hold their items, on a background without axes, ticks or grid.
- A good version shows: semi-transparent circle fills, as the Notes ask, so the overlapping regions remain visible through each other and every zone can be told apart in both themes.
- A good version shows: every item label inside its assigned zone, as text only or with a small point marker, as the Notes ask; the zone is the data, and the position within it is a layout choice that spreads labels out so they stay clear of their neighbors.
- A good version shows: each category name outside its circle, on the circle's outer side and away from the diagram's center, as the Notes ask, so it cannot be taken for an item.
- A good version shows: items of the outside zone, when the data has any, in the surrounding whitespace and clearly separated from the circles, as the Notes ask.
- Expected, not a defect: zones holding very different numbers of items, including a zone with a single item or none, irregular label positions within a zone, and no counts, numeric scale or legend, because names and membership are the whole content.
