# volcano-basic: Volcano Plot for Statistical Significance

## Description

A volcano plot displays statistical significance (-log10 p-value) on the y-axis versus effect size (log2 fold change) on the x-axis. Points are typically color-coded to highlight features that are both statistically significant and have large effect sizes. The plot gives an overview of a comparison of two groups in which many features are tested at once, most often genes, proteins or metabolites. An MA plot shows the same fold changes against mean abundance instead of significance, and a Manhattan plot shows significance along the genome instead of against effect size.

## Applications

- Identifying differentially expressed genes between treatment and control conditions in RNA-seq experiments
- Detecting significantly altered proteins in mass spectrometry-based proteomics studies
- Visualizing metabolite changes in metabolomics comparisons between disease and healthy states

## Data

- `log2_fold_change` (numeric) - Effect size representing the magnitude of change (x-axis)
- `neg_log10_pvalue` (numeric) - -log10 of the p-value, raw or adjusted for multiple testing (y-axis)
- `label` (string, optional) - Gene/protein/feature identifier for annotations
- `significant` (boolean, optional) - Whether the study calls the feature significant; it replaces the significance cutoff, and the fold-change cutoff still applies. Without it, both cutoffs decide
- Size: 100-10000 features typical for omics data
- Example: one invented comparison of two groups with p-values adjusted for testing many features at once. Most features are unchanged and crowd the bottom of the plot, larger changes tend to be more significant but only loosely, and a small share of all features passes both cutoffs. Invented codes of the kind the field uses, such as locus tags for genes, are enough as names

## Notes

- Draw a horizontal line at the significance cutoff and two vertical lines at the same distance on either side of zero; 0.05 on the p-values drawn, raw or adjusted (-log10 ≈ 1.3), and a log2 fold change of ±1 (a 2-fold change) are common defaults, and a study's own cutoffs replace them
- Color a feature red (up) or blue (down) only when it passes both cutoffs; every other one is gray, even a highly significant one between the vertical lines. A flag in the data replaces the significance cutoff, not the fold-change one. The legend says up-regulated, increased or what fits the data
- The y-axis title says which p-values are drawn: "p-value" for raw ones, "adjusted p-value", "FDR" or "q-value" for adjusted ones, the data's own word if it is unclear; the significance line is on that same scale. A p-value of 0 is drawn just above that line and all other points, not dropped
- Where the two groups are known, the x-axis title or a short subtitle says which is compared with which, for example "log2 fold change (treated vs. control)", so that up and down have a meaning
- If features are named, name only a few that pass both cutoffs, the highest or the farthest out unless others are asked for; each name is right beside its own point or joined to it by a thin line, and clear of the other names
- Use alpha transparency to handle overlapping points in dense datasets; the colored points can be more opaque than the gray ones, so that a single colored point is stronger than a single gray one in both themes

## What a good version looks like

- A good version shows: one point per feature at its log2 fold change on the x axis and its -log10 p-value on the y axis, every point at its values and never jittered or displaced to thin the cloud.
- A good version shows: a horizontal significance threshold line and two vertical fold-change threshold lines, one on each side of zero, as the Notes ask, at their threshold values and visible through the points in both themes.
- A good version shows: points colored by status: red for features beyond both cutoffs on the up side, blue for those on the down side, gray for all others, with a single colored point standing out more than a single gray one in both themes.
- A good version shows: one loose cloud, densest near the bottom around zero change, where transparency lets overlapping points read as density; it rises into an arm on each side, with few points high up between the arms; most points are gray, and the colored ones carry the cloud on instead of standing apart as blocks.
- A good version shows: the basic variant's single comparison: points, threshold lines, status colors and, where drawn, a few names tied to their points; a short threshold label or a count per status may be added, but no other reference lines, highlighted regions, size encoding, marginal plots or other callouts.
- Expected, not a defect: heavy overplotting near the base, a stray gray point high between the arms, unequal arms, gray points that pass only one cutoff, level rows where adjusted p-values tie, gaps around the colored points where they are few, most features unnamed, and field-style codes such as locus tags as names.
