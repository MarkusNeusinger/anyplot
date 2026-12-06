#' anyplot.ai
#' ks-test-comparison: Kolmogorov-Smirnov Plot for Distribution Comparison
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-11-27

library(ggplot2)
library(scales)
library(ragg)

# Theme tokens — Imprint palette
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)  # INK at 15 %, the style guide's grid tone

IMPRINT_PALETTE <- c(
  "#009E73",  # 1 — brand green
  "#C475FD",  # 2 — lavender
  "#4467A3",  # 3 — blue
  "#BD8233",  # 4 — ochre
  "#AE3030",  # 5 — matte red
  "#2ABCCD",  # 6 — cyan
  "#954477",  # 7 — rose
  "#99B314"   # 8 — lime
)

# Constants
LABEL_Y <- 0.18  # height of the D / p box, as a share of the cumulative axis

# Columns: set these to your table's column names
GOOD <- "Good Customers"  # role: sample1
BAD  <- "Bad Customers"   # role: sample2

# Data: credit scoring — Good vs Bad customer scores, replace this block with your own table, for example df <- read.csv("scores.csv", check.names = FALSE)
set.seed(42)
df <- tibble::tibble(
  !!GOOD := rnorm(500, mean = 680, sd = 60),
  !!BAD  := rnorm(500, mean = 580, sd = 80)
)

# Plot: reads only df and the constants above
good_scores <- na.omit(df[[GOOD]])
bad_scores  <- na.omit(df[[BAD]])
groups      <- c(GOOD, BAD)

# Kolmogorov-Smirnov test
ks_result <- ks.test(good_scores, bad_scores)

# Maximum vertical distance between the ECDFs
all_x   <- sort(unique(c(good_scores, bad_scores)))
good_y  <- ecdf(good_scores)(all_x)
bad_y   <- ecdf(bad_scores)(all_x)
max_idx <- which.max(abs(good_y - bad_y))
ks_x    <- all_x[max_idx]
ks_seg  <- data.frame(x = ks_x, y = min(good_y[max_idx], bad_y[max_idx]),
                      yend = max(good_y[max_idx], bad_y[max_idx]))

annot <- paste0(
  "D = ", round(as.numeric(ks_result$statistic), 3),
  "\np = ", formatC(ks_result$p.value, format = "e", digits = 2)
)

long <- data.frame(
  score = c(good_scores, bad_scores),
  group = factor(c(rep(GOOD, length(good_scores)), rep(BAD, length(bad_scores))),
                 levels = groups)
)

p <- ggplot(long, aes(x = score, color = group, linetype = group)) +
  stat_ecdf(geom = "step", linewidth = 1.2, pad = FALSE) +
  geom_segment(
    data = ks_seg,
    aes(x = x, xend = x, y = y, yend = yend),
    color       = INK,
    linewidth   = 0.9,
    linetype    = "dotdash",
    inherit.aes = FALSE
  ) +
  annotate(
    "label",
    x             = ks_x + 0.24 * diff(range(all_x)),
    y             = LABEL_Y,
    label         = annot,
    color         = INK,
    fill          = ELEVATED_BG,
    size          = 3.0,
    hjust         = 0,
    label.padding = unit(0.4, "lines"),
    linewidth     = 0.25,
    border.colour = INK_SOFT,
    label.r       = unit(0.12, "lines")
  ) +
  scale_color_manual(
    name   = NULL,
    values = setNames(c(IMPRINT_PALETTE[1], IMPRINT_PALETTE[5]), groups)  # semantic: bad -> matte red
  ) +
  scale_linetype_manual(
    name   = NULL,
    values = setNames(c("solid", "longdash"), groups)
  ) +
  scale_y_continuous(
    labels = percent_format(accuracy = 1),
    limits = c(0, 1),
    expand = expansion(mult = c(0.01, 0.03))
  ) +
  scale_x_continuous(expand = expansion(mult = c(0.02, 0.06))) +
  labs(
    title = "ks-test-comparison · r · ggplot2 · anyplot.ai",
    x     = "Credit Score",
    y     = "Cumulative Proportion"
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG,     color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG,     color = NA),
    panel.grid.major  = element_line(color = GRID,       linewidth = 0.3),
    panel.grid.minor  = element_blank(),
    panel.border      = element_blank(),
    axis.title        = element_text(color = INK,        size = 10),
    axis.text         = element_text(color = INK_SOFT,   size = 8),
    axis.line         = element_line(color = INK_SOFT,   linewidth = 0.4),
    plot.title        = element_text(color = INK,        size = 12,
                                     face = "bold",
                                     margin = margin(b = 10)),
    plot.margin       = margin(t = 16, r = 24, b = 12, l = 12),
    legend.background = element_rect(fill = ELEVATED_BG, color = INK_SOFT,
                                     linewidth = 0.3),
    legend.text       = element_text(color = INK_SOFT,   size = 8),
    legend.title      = element_text(color = INK,        size = 10),
    legend.position   = "bottom",
    legend.key.width  = unit(1.5, "cm")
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
