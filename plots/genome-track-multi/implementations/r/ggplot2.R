#' anyplot.ai
#' genome-track-multi: Genome Track Viewer
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-07

library(ggplot2)
library(ragg)

# Theme tokens (Imprint palette — theme-adaptive chrome)
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"

# Imprint categorical palette — hybrid-v3 sort, first series always #009E73
IMPRINT_PALETTE <- c(
  "#009E73",  # 1 brand green
  "#C475FD",  # 2 lavender
  "#4467A3",  # 3 blue
  "#BD8233",  # 4 ochre
  "#AE3030",  # 5 matte red
  "#2ABCCD",  # 6 cyan
  "#954477",  # 7 rose
  "#99B314"   # 8 lime
)

# Constants
# Semantic colours by feature type; any other category takes the next palette entry
FEATURE_COLORS <- c(
  Promoter = IMPRINT_PALETTE[5], Enhancer = IMPRINT_PALETTE[6],
  SNP = IMPRINT_PALETTE[4], Indel = IMPRINT_PALETTE[7]
)

# Columns: set these to your table's column names
CHROMOSOME   <- "Chromosome"    # role: chromosome
START        <- "Start (bp)"    # role: start
END          <- "End (bp)"      # role: end
TRACK        <- "Track"         # role: track
FEATURE_TYPE <- "Feature type"  # role: feature_type
VALUE        <- "Value"         # role: value
STRAND       <- "Strand"        # role: strand
LABEL        <- "Label"         # role: label

# Data: replace this block with your own table, for example df <- read.csv("features.csv", check.names = FALSE)
set.seed(42)
exons <- tibble::tibble(
  !!CHROMOSOME   := "chr12",
  !!START        := c(1010000, 1025000, 1045000, 1070000, 1082000),
  !!END          := c(1018000, 1035000, 1060000, 1078000, 1095000),
  !!TRACK        := "Genes",
  !!FEATURE_TYPE := "exon",
  !!VALUE        := NA_real_,
  !!STRAND       := c("+", "+", "+", "-", "-"),
  !!LABEL        := c("ANYP1", "ANYP1", "ANYP1", "ANYP2", "ANYP2")
)

# Coverage: a slow wave plus elevated depth over every exon (transcribed segments)
cov_start  <- seq(1000000, 1099500, by = 500)
wave       <- 80 + 35 * sin((cov_start - min(cov_start)) / (max(cov_start) - min(cov_start)) * pi * 2.5)
exon_boost <- numeric(length(cov_start))
for (i in seq_len(nrow(exons))) {
  inside <- cov_start >= exons[[START]][i] & cov_start <= exons[[END]][i]
  exon_boost[inside] <- rnorm(sum(inside), mean = 90, sd = 20)
}
coverage <- tibble::tibble(
  !!CHROMOSOME   := "chr12",
  !!START        := cov_start,
  !!END          := cov_start + 500,
  !!TRACK        := "Coverage",
  !!FEATURE_TYPE := "read depth",
  !!VALUE        := pmax(3, wave + exon_boost + rnorm(length(cov_start), 0, 8)),
  !!STRAND       := NA_character_,
  !!LABEL        := NA_character_
)

variant_pos <- c(1013000, 1016500, 1028000, 1031500, 1039000,
                 1052000, 1057500, 1071000, 1084500, 1089000, 1093000)
variants <- tibble::tibble(
  !!CHROMOSOME   := "chr12",
  !!START        := variant_pos,
  !!END          := variant_pos,
  !!TRACK        := "Variants",
  !!FEATURE_TYPE := c("SNP", "SNP", "Indel", "SNP", "SNP",
                      "SNP", "Indel", "SNP", "SNP", "SNP", "Indel"),
  !!VALUE        := c(55, 90, 40, 75, 30, 88, 62, 46, 95, 72, 50),
  !!STRAND       := NA_character_,
  !!LABEL        := NA_character_
)

regulatory <- tibble::tibble(
  !!CHROMOSOME   := "chr12",
  !!START        := c(1006000, 1022000, 1093000),
  !!END          := c(1011000, 1027000, 1098000),
  !!TRACK        := "Regulatory",
  !!FEATURE_TYPE := c("Promoter", "Enhancer", "Promoter"),
  !!VALUE        := NA_real_,
  !!STRAND       := NA_character_,
  !!LABEL        := NA_character_
)

df <- rbind(exons, coverage, variants, regulatory)

# Plot: reads only df and the constants above
df[[TRACK]] <- factor(df[[TRACK]], levels = unique(df[[TRACK]]))
df$track    <- df[[TRACK]]  # facet variable shared by every layer's data
region      <- c(min(df[[START]]), max(df[[END]]))
span        <- diff(region)

# Tracks are told apart by what their rows carry, not by name: genes have a strand,
# coverage and variants have a value (coverage spans intervals, a variant is one position),
# regulatory elements have neither
has_strand  <- !is.na(df[[STRAND]])
has_value   <- !is.na(df[[VALUE]])
genes_df    <- df[has_strand, ]
coverage_df <- df[has_value & df[[END]] > df[[START]], ]
variants_df <- df[has_value & df[[END]] == df[[START]], ]
reg_df      <- df[!has_strand & !has_value, ]

# Genes: legend name per gene with its strand, one intron per gap between exons
genes_df$gene <- paste0(genes_df[[LABEL]], " (", genes_df[[STRAND]], ")")
genes_df$gene <- factor(genes_df$gene, levels = unique(genes_df$gene))
introns <- do.call(rbind, lapply(split(genes_df, genes_df[[LABEL]]), function(g) {
  g <- g[order(g[[START]]), ]
  data.frame(
    x      = head(g[[END]], -1),
    xend   = tail(g[[START]], -1),
    strand = ifelse(g[[STRAND]][1] == "+", 1, -1),
    track  = g[[TRACK]][1]
  )
}))
gene_labels <- do.call(rbind, lapply(split(genes_df, genes_df[[LABEL]]), function(g) {
  data.frame(x = (min(g[[START]]) + max(g[[END]])) / 2, label = g[[LABEL]][1], track = g[[TRACK]][1])
}))

# Strand chevron in each intron: two short arms meeting at the intron midpoint
chev_x  <- (introns$x + introns$xend) / 2
chev_arm <- 0.011 * span
chevrons <- data.frame(
  x     = rep(chev_x - introns$strand * chev_arm, 2),
  xend  = rep(chev_x, 2),
  y     = 0.4 + rep(c(0.13, -0.13), each = length(chev_x)),
  yend  = rep(0.4, 2 * length(chev_x)),
  track = rep(introns$track, 2)
)

reg_labels <- data.frame(
  x     = (reg_df[[START]] + reg_df[[END]]) / 2,
  label = reg_df[[FEATURE_TYPE]],
  track = reg_df[[TRACK]]
)

# Range anchors: every panel spans the same region; a track with values gets headroom
# above its tallest mark, the layout tracks (genes, regulatory) a 0 to 1.05 band
track_levels <- levels(df[[TRACK]])
track_top <- vapply(track_levels, function(t) {
  v <- df[[VALUE]][df[[TRACK]] == t]
  if (all(is.na(v))) 1.05 else max(v, na.rm = TRUE) * 1.12
}, numeric(1))
x_anchor <- data.frame(
  position = rep(region, times = length(track_levels)),
  y_dummy  = as.vector(rbind(0, track_top)),
  track    = factor(rep(track_levels, each = 2), levels = track_levels)
)

# Colours: genes take palette entries in order, feature types their semantic colour
fill_levels <- c(levels(genes_df$gene), unique(reg_df[[FEATURE_TYPE]]))
fill_cols   <- setNames(IMPRINT_PALETTE[seq_along(fill_levels)], fill_levels)
known       <- intersect(names(FEATURE_COLORS), fill_levels)
fill_cols[known] <- FEATURE_COLORS[known]
variant_levels <- unique(variants_df[[FEATURE_TYPE]])
variant_cols   <- setNames(IMPRINT_PALETTE[seq_along(variant_levels) + 3], variant_levels)
known          <- intersect(names(FEATURE_COLORS), variant_levels)
variant_cols[known] <- FEATURE_COLORS[known]

# Value ticks only on tracks that carry a quantity (their range is far above the 0-1 layout band)
value_breaks <- function(lim) {
  if (lim[2] > 2) pretty(c(0, lim[2]), n = 3) else numeric(0)
}

# Strip labels: a track named in the lookup gets its quantity on a second line,
# any other track keeps its name alone
TRACK_QUANTITY <- c(Coverage = "read depth (×)", Variants = "quality score")
strip_label <- function(t) {
  q <- unname(TRACK_QUANTITY[as.character(t)])
  ifelse(is.na(q), as.character(t), paste0(t, "\n", q))
}

p <- ggplot() +
  geom_blank(data = x_anchor, aes(x = position, y = y_dummy)) +

  # Genes: intron lines, strand chevrons, exon rectangles, gene names
  geom_segment(
    data = introns,
    aes(x = x, xend = xend, y = 0.4, yend = 0.4),
    color = INK_SOFT, linewidth = 0.5
  ) +
  geom_segment(
    data = chevrons,
    aes(x = x, xend = xend, y = y, yend = yend),
    color = INK, linewidth = 0.5
  ) +
  geom_rect(
    data = genes_df,
    aes(xmin = .data[[START]], xmax = .data[[END]], ymin = 0.15, ymax = 0.65, fill = gene),
    color = NA
  ) +
  geom_text(
    data  = gene_labels,
    aes(x = x, y = 0.88, label = label),
    color = INK, size = 3.0, fontface = "italic"
  ) +

  # Coverage: filled area of read depth from zero
  geom_area(
    data      = coverage_df,
    aes(x = .data[[START]], y = .data[[VALUE]]),
    fill      = IMPRINT_PALETTE[3],
    alpha     = 0.65,
    color     = IMPRINT_PALETTE[3],
    linewidth = 0.25
  ) +

  # Variants: lollipops (stem + head) from the baseline, coloured by variant type
  geom_segment(
    data      = variants_df,
    aes(x = .data[[START]], xend = .data[[START]], y = 0, yend = .data[[VALUE]],
        color = .data[[FEATURE_TYPE]]),
    linewidth = 0.7
  ) +
  geom_point(
    data = variants_df,
    aes(x = .data[[START]], y = .data[[VALUE]], color = .data[[FEATURE_TYPE]]),
    size = 2.8
  ) +

  # Regulatory elements: coloured boxes spanning each element, labelled below
  geom_rect(
    data  = reg_df,
    aes(xmin = .data[[START]], xmax = .data[[END]], ymin = 0.35, ymax = 0.95,
        fill = .data[[FEATURE_TYPE]]),
    color = NA
  ) +
  geom_text(
    data  = reg_labels,
    aes(x = x, y = 0.15, label = label),
    color = INK, size = 2.9, fontface = "bold"
  ) +

  facet_grid(track ~ ., scales = "free_y", space = "fixed", switch = "y",
             labeller = labeller(track = strip_label)) +

  scale_x_continuous(
    name   = paste(df[[CHROMOSOME]][1], "position (Mb)"),
    labels = function(x) sprintf("%.3f", x / 1e6),
    expand = c(0.02, 0)
  ) +
  scale_y_continuous(name = NULL, breaks = value_breaks) +

  scale_fill_manual(name = NULL, values = fill_cols) +
  scale_color_manual(name = "Variant", values = variant_cols) +
  guides(fill = guide_legend(order = 1), colour = guide_legend(order = 2)) +

  labs(title = "genome-track-multi · r · ggplot2 · anyplot.ai") +

  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.x = element_blank(),
    panel.grid.major.y = element_line(color = INK_MUTED, linewidth = 0.15),
    panel.grid.minor   = element_blank(),
    panel.border       = element_rect(color = INK_SOFT, fill = NA, linewidth = 0.4),
    panel.spacing      = unit(0.15, "lines"),
    axis.title.x       = element_text(color = INK, size = 10,
                                      margin = margin(t = 6)),
    axis.text.x        = element_text(color = INK_SOFT, size = 8),
    axis.text.y        = element_text(color = INK_SOFT, size = 7),
    axis.ticks.y       = element_blank(),
    plot.title         = element_text(color = INK, size = 12, face = "plain",
                                      margin = margin(b = 10)),
    strip.placement    = "outside",
    strip.text.y.left  = element_text(color = INK, size = 9, face = "bold",
                                      angle = 0, hjust = 0,
                                      margin = margin(l = 4, r = 4)),
    strip.background   = element_rect(fill = ELEVATED_BG, color = INK_SOFT,
                                      linewidth = 0.4),
    legend.background  = element_rect(fill = ELEVATED_BG, color = INK_SOFT,
                                      linewidth = 0.4),
    legend.text        = element_text(color = INK_SOFT, size = 8),
    legend.title       = element_text(color = INK, size = 9),
    legend.position    = "bottom",
    legend.key.size    = unit(0.4, "cm"),
    plot.margin        = margin(12, 12, 8, 8)
  )

# Save
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)
