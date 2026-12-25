# circos-basic: Circos Plot

## Description

A Circos plot is a circular visualization that displays data on concentric tracks arranged around a circle, with ribbons connecting related segments across the circular layout. The form takes its name from Circos, a tool that Martin Krzywinski and colleagues published in 2009 for comparing genomes. It excels at showing relationships between segments together with further data about each segment on tracks of their own. Its data tracks set it apart from a chord diagram: where the connections are the only data, a chord diagram shows them more plainly.

## Applications

- Visualizing chromosomal rearrangements and genomic structural variations in bioinformatics
- Displaying trade flows or migration patterns between countries or regions
- Showing dependencies and relationships between software modules or system components
- Analyzing how often categories occur together, such as topics in the same articles

## Data

- `source` (categorical) - Origin segment or category identifier
- `target` (categorical) - Destination segment or category identifier
- `value` (numeric) - Connection strength or flow magnitude between segments
- `segment_size` (numeric, optional) - Size of each segment on the outer ring
- `source_position`, `target_position` (numeric, optional) - where the connection starts on its source and on its target segment, in the unit of `segment_size`
- `source_group`, `target_group` (categorical, optional) - the group of the connection's source and target segment, for coloring by group where the segments outnumber the palette
- `track_data` (numeric) - Values for 1-3 concentric data tracks (at least one): one value per segment, preferably one that the ribbons do not already show, or several along each segment where it has a scale of its own, such as position on a chromosome
- `track_position` (numeric, optional) - Position of a track value along its segment, where a track holds several per segment
- Size: 5-8 segments with 10-40 connections; up to about 24 segments where a color stands for a group of them
- Example: The parts of one system with what passes between them as ribbons, and an inner track with a quantity of each part that the ribbons do not show; or invented chromosomes drawn by length, with the sequence that pairs of them share as ribbons where it lies on each, and the gene density in equal windows along each one

## Notes

- Arrange the segments around the circle with gaps between them, each arc as long as its segment's size or, without sizes, as its ribbon ends together; a natural order, such as chromosome number, reads best clockwise, otherwise the order is a layout choice
- Ribbon width should be proportional to the connection value, on one scale for the whole plot; on each segment the ribbon ends sit side by side along the arc or, where the data gives their positions on it, at these positions, never all on one spot
- Where segments are connected in both directions, show both, as separate ribbons, each as wide at its target as at its source; where every connected pair goes both ways, one ribbon per pair also works, with a width at each end equal to the value leaving that segment
- Use one distinct color per segment; where the segments outnumber the palette, use one color per group if the data names groups, otherwise one color for all, and let the names tell the segments apart
- Draw 1-3 concentric tracks inside the outer ring for additional data, each with its quantity and its scale in a caption or key

## What a good version looks like

- A good version shows: an outer ring of segments around one circle, separated by gaps, each named at its own arc with no name upside down; arc lengths follow the segment sizes or else the sum of the ribbon ends on each segment; a caption says what the arc length means unless the ribbon ends fill the arcs.
- A good version shows: every connection in a ribbon that reaches both segments it joins, both directions as the Notes ask; ribbon ends as wide as the value, on one scale for the whole plot, side by side on each segment or at the positions the data gives, never all on one spot; a caption or key says what the width means.
- A good version shows: one distinct color per segment, or as the Notes say where segments outnumber the palette, used for the segment and whatever is colored by it; each ribbon takes the color of a segment it connects, the source where it runs one way, and stays translucent enough to follow at crossings in both themes.
- A good version shows: one to three data tracks as rings inside the outer ring, aligned with the segments they describe and clear of the ribbons; a caption or key names each track's quantity and gives its scale, such as the value of a full bar or both ends of a color ramp, and bars grow from zero or a stated lower end.
- A good version shows: the basic variant's segment ring, ribbons and the inner data tracks the Notes ask for: no highlighted ribbons or segments, reference lines other than a track's own zero or scale, callouts or annotations of the strongest connection, or second circle or panel.
- Expected, not a defect: ribbons that narrow on their way through the circle without twisting, ribbons that cross and pile up in its middle, blended color where they overlap, hair-thin ribbons for weak connections, and segments of very unequal length.
