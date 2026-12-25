# volcano-basic: Volcano Plot for Statistical Significance

## Description

A volcano plot displays statistical significance (-log10 p-value) on the y-axis versus effect size (log2 fold change) on the x-axis. Points are typically color-coded to highlight features that are both statistically significant and have large effect sizes. It gives the overview of a comparison of two groups in which many features are tested at once, most often genes, proteins or metabolites. An MA plot shows the same fold changes against mean abundance instead of significance, and a Manhattan plot shows significance along the genome instead of against effect size.

## Applications

- Identifying differentially expressed genes between treatment and control conditions in RNA-seq experiments
- Detecting significantly altered proteins in mass spectrometry-based proteomics studies
- Visualizing metabolite changes in metabolomics comparisons between disease and healthy states

## Data

- `log2_fold_change` (numeric) - Effect size representing the magnitude of change (x-axis)
- `neg_log10_pvalue` (numeric) - -log10 of the p-value, raw or adjusted for multiple testing (y-axis)
- `label` (string, optional) - Gene/protein/feature identifier for annotations
- `significant` (boolean, optional) - Whether the feature passes both cutoffs; without it, the status follows from the two cutoffs
- Size: 100-10000 features typical for omics data
- Example: one invented comparison of two groups with p-values adjusted for testing many features at once: most features are unchanged and crowd the bottom of the plot, larger changes tend to be more significant but only loosely, and a small share of all features passes both cutoffs. Features carry invented codes of the kind the field uses, such as locus tags for genes

## Notes

- Draw a horizontal line at the significance cutoff and two vertical lines at the same distance on either side of zero; an adjusted p-value of 0.05 (-log10 ≈ 1.3) and a log2 fold change of ±1 (a 2-fold change) are common defaults, and a study's own cutoffs replace them
- Color a feature red (up) or blue (down) only when it passes both cutoffs; every other feature is gray, also a highly significant one between the two vertical lines. The legend names the two directions in the words of the data, for example up-regulated for genes or increased for metabolites
- The y-axis title says which p-values are drawn: a plain "p-value" means raw, so adjusted ones are called adjusted, FDR or q-value; the significance line is the cutoff on that same scale. A p-value stored as 0 is drawn just above the highest other point, not dropped
- The x-axis title or a short subtitle says which group is compared with which, for example "log2 fold change (treated vs. control)", so that up and down have a meaning
- If features are named, name only a few of the most extreme ones that pass both cutoffs, each name right beside its own point or joined to it by a thin line, and clear of the other names
- Use alpha transparency to handle overlapping points in dense datasets; the colored points can be more opaque than the gray ones, so that they stay the stronger ones in both themes

## What a good version looks like

- A good version shows: one point per feature at its log2 fold change on the x axis and its -log10 p-value on the y axis, every point at its values and never jittered or displaced to thin the cloud.
- A good version shows: a horizontal significance threshold line and two vertical fold-change threshold lines, one on each side of zero, as the Notes ask, at their threshold values and visible through the points in both themes.
- A good version shows: points colored by status: red for features beyond both cutoffs on the up side, blue for those on the down side, gray for all others, so the colored points stand out against the gray mass in both themes.
- A good version shows: one continuous cloud, densest near the bottom around zero change, where transparency lets overlapping points read as density, and rising into two loose arms, with little high above zero change; most points are gray, and the colored ones continue the cloud instead of forming clumps.
- A good version shows: the basic variant's single comparison: points, threshold lines, status colors and, where drawn, a few names, each tied to its own point; a short label on a threshold line or a count in the legend may be added, but no further lines, highlighted regions, size encoding, marginal plots or callouts.
- Expected, not a defect: heavy overplotting near the base, a few gray points high above zero change, arms of unequal height or size, gray points that pass only one of the two cutoffs, level rows of points where adjusted p-values tie, most features left unlabeled, and neutral codes such as locus tags as names.
