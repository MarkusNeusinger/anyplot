#' anyplot.ai
#' genome-track-multi: Genome Track Viewer
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-02

library(ggplot2)
library(ragg)

# Theme tokens (Imprint palette — theme-adaptive chrome)
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"

# Imprint categorical palette — first series always #009E73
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

# Columns: set these to your table's column names
CHROMOSOME   <- "chromosome"    # role: chromosome
START        <- "start"         # role: start
END          <- "end"           # role: end
TRACK        <- "track"         # role: track
FEATURE_TYPE <- "feature_type"  # role: feature_type
VALUE        <- "value"         # role: value
STRAND       <- "strand"        # role: strand
LABEL        <- "label"         # role: label

# Data: replace this block with your own table, for example df <- read.csv("features.csv", check.names = FALSE)
set.seed(42)
exon_start <- c(1010000, 1025000, 1045000, 1070000, 1082000)
exon_end   <- c(1018000, 1035000, 1060000, 1078000, 1095000)
cov_pos    <- seq(1000000, 1100000, by = 500)
exon_boost <- numeric(length(cov_pos))
for (i in seq_along(exon_start)) {
  idx <- cov_pos >= exon_start[i] & cov_pos <= exon_end[i]
  exon_boost[idx] <- rnorm(sum(idx), mean = 90, sd = 20)
}
depth <- pmax(3, 80 + 35 * sin((cov_pos - 1000000) / 100000 * pi * 2.5) +
                exon_boost + rnorm(length(cov_pos), 0, 8))
var_pos <- c(1013000, 1016500, 1028000, 1031500, 1039000,
             1052000, 1057500, 1071000, 1084500, 1089000, 1093000)
var_qual <- c(55, 90, 40, 75, 30, 88, 62, 46, 95, 72, 50)
var_type <- c("SNP", "SNP", "Indel", "SNP", "SNP",
              "SNP", "Indel", "SNP", "SNP", "SNP", "Indel")
reg_start <- c(1006000, 1022000, 1067000)
reg_end   <- c(1011000, 1027000, 1072500)
reg_type  <- c("Promoter", "Enhancer", "Promoter")
df <- tibble::tibble(
  !!CHROMOSOME   := "chr12",
  !!START        := c(exon_start, cov_pos, var_pos, reg_start),
  !!END          := c(exon_end, cov_pos + 500, var_pos, reg_end),
  !!TRACK        := factor(
    rep(c("Genes", "Coverage (read depth)", "Variants (quality)", "Regulatory"),
        times = c(5, length(cov_pos), length(var_pos), 3)),
    levels = c("Genes", "Coverage (read depth)", "Variants (quality)", "Regulatory")),
  !!FEATURE_TYPE := c(rep("exon", 5), rep("depth", length(cov_pos)), var_type, reg_type),
  !!VALUE        := c(rep(NA, 5), depth, var_qual, rep(NA, 3)),
  !!STRAND       := c(c("+", "+", "+", "-", "-"),
                      rep(NA, length(cov_pos) + length(var_pos) + 3)),
  !!LABEL        := c(c("TMEM777", "TMEM777", "TMEM777", "FAM999A", "FAM999A"),
                      rep(NA, length(cov_pos) + length(var_pos) + 3))
)

# Plot: reads only df and the constants above
tracks <- unique(as.character(df[[TRACK]]))
df[["panel"]] <- factor(as.character(df[[TRACK]]), levels = tracks)
region <- c(min(df[[START]]), max(df[[END]]))
FORWARD <- "+"  # strand value that points right
VARIANT_POS <- c(4, 7, 8)  # Imprint positions for variant types: ochre, rose, lime

# Genes: exon rectangles, one intron line and strand chevrons per gene
exons <- df[df[["panel"]] == tracks[1], ]
exons[["fill_key"]] <- sprintf("%s (%s)", exons[[LABEL]], sub("-", "−", exons[[STRAND]]))
exons <- exons[order(exons[[START]]), ]
gene_ids   <- unique(exons[[LABEL]])
gene_spans <- do.call(rbind, lapply(gene_ids, function(g) {
  e <- exons[exons[[LABEL]] == g, ]
  data.frame(name = g, x = min(e[[START]]), xend = max(e[[END]]),
             sign = if (identical(e[[STRAND]][1], FORWARD)) 1 else -1)
}))
names(gene_spans)[1] <- LABEL
gene_spans[["panel"]] <- factor(tracks[1], levels = tracks)
exons[["panel"]] <- factor(tracks[1], levels = tracks)

# Introns: the gap between consecutive exons of one gene; a chevron sits mid-gap
chev_arm <- 0.011 * diff(region)
chev_h   <- 0.13
introns <- do.call(rbind, lapply(gene_ids, function(g) {
  e <- exons[exons[[LABEL]] == g, ]
  if (nrow(e) < 2) return(NULL)
  data.frame(mid = (e[[END]][-nrow(e)] + e[[START]][-1]) / 2,
             sign = if (identical(e[[STRAND]][1], FORWARD)) 1 else -1)
}))
chevrons <- data.frame(
  x     = rep(introns$mid - introns$sign * chev_arm, 2),
  xend  = rep(introns$mid, 2),
  y     = 0.4 + rep(c(chev_h, -chev_h), each = nrow(introns)),
  yend  = 0.4,
  panel = factor(tracks[1], levels = tracks)
)

# Coverage: filled area from the track's own zero baseline
coverage <- df[df[["panel"]] == tracks[2], ]

# Variants: lollipops measured from the baseline
variants <- df[df[["panel"]] == tracks[3], ]
variant_types <- unique(variants[[FEATURE_TYPE]])
variant_cols  <- setNames(IMPRINT_PALETTE[VARIANT_POS[seq_along(variant_types)]], variant_types)

# Regulatory: coloured rectangles with the element type beneath
reg <- df[df[["panel"]] == tracks[4], ]
reg_types <- unique(reg[[FEATURE_TYPE]])
reg_text <- data.frame(
  x     = (reg[[START]] + reg[[END]]) / 2,
  name  = reg[[FEATURE_TYPE]],
  panel = reg[["panel"]]
)
names(reg_text)[2] <- LABEL

# One fill scale for gene strands and regulatory element types
fill_cols <- c(
  setNames(IMPRINT_PALETTE[seq_along(unique(exons[["fill_key"]]))], unique(exons[["fill_key"]])),
  setNames(IMPRINT_PALETTE[4 + seq_along(reg_types)], reg_types)
)

# Anchors give every facet the same x range and each quantitative track
# its own y range, with headroom above the tallest mark
panel_top <- vapply(tracks, function(t) {
  v <- df[[VALUE]][df[["panel"]] == t]
  if (all(is.na(v))) 1.05 else max(v, na.rm = TRUE) * 1.12
}, numeric(1))
x_anchor <- data.frame(
  position = rep(region, times = length(tracks)),
  y_dummy  = as.vector(rbind(0, panel_top)),
  panel    = factor(rep(tracks, each = 2), levels = tracks)
)

# Value ticks only on the two quantitative tracks (upper limit above 2)
value_breaks <- function(lim) {
  if (lim[2] <= 2) return(numeric(0))
  b <- pretty(c(0, lim[2]), n = 3)
  b[b <= lim[2]]
}

p <- ggplot() +
  geom_blank(data = x_anchor, aes(x = position, y = y_dummy)) +
  geom_segment(
    data = gene_spans,
    aes(x = x, xend = xend, y = 0.4, yend = 0.4),
    color = INK_SOFT, linewidth = 0.5
  ) +
  geom_segment(
    data = chevrons,
    aes(x = x, xend = xend, y = y, yend = yend),
    color = INK, linewidth = 0.5
  ) +
  geom_rect(
    data = exons,
    aes(xmin = .data[[START]], xmax = .data[[END]], ymin = 0.15, ymax = 0.65,
        fill = fill_key),
    color = NA
  ) +
  geom_text(
    data  = gene_spans,
    aes(x = (x + xend) / 2, y = 0.88, label = .data[[LABEL]]),
    color = INK, size = 3.0, fontface = "italic"
  ) +
  geom_area(
    data      = coverage,
    aes(x = .data[[START]], y = .data[[VALUE]]),
    fill      = IMPRINT_PALETTE[3],
    alpha     = 0.65,
    color     = IMPRINT_PALETTE[3],
    linewidth = 0.25
  ) +
  geom_segment(
    data      = variants,
    aes(x = .data[[START]], xend = .data[[START]], y = 0, yend = .data[[VALUE]],
        color = .data[[FEATURE_TYPE]]),
    linewidth = 0.7
  ) +
  geom_point(
    data = variants,
    aes(x = .data[[START]], y = .data[[VALUE]], color = .data[[FEATURE_TYPE]]),
    size = 2.8
  ) +
  geom_rect(
    data  = reg,
    aes(xmin = .data[[START]], xmax = .data[[END]], ymin = 0.35, ymax = 0.95,
        fill = .data[[FEATURE_TYPE]]),
    alpha = 0.85, color = NA
  ) +
  geom_text(
    data  = reg_text,
    aes(x = x, y = 0.15, label = .data[[LABEL]]),
    color = INK, size = 2.9, fontface = "bold"
  ) +
  facet_grid(panel ~ ., scales = "free_y", space = "fixed", switch = "y") +
  scale_x_continuous(
    name   = paste(df[[CHROMOSOME]][1], "position (Mb)"),
    labels = function(x) sprintf("%.3f", x / 1e6),
    expand = c(0.02, 0)
  ) +
  scale_y_continuous(name = NULL, breaks = value_breaks) +
  scale_fill_manual(name = NULL, values = fill_cols) +
  scale_color_manual(name = "Variant", values = variant_cols) +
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
