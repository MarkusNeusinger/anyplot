#' anyplot.ai
#' curve-oc: Operating Characteristic (OC) Curve
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(scales)
library(ragg)

# Theme tokens (Imprint palette — theme-adaptive chrome)
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

IMPRINT_PALETTE <- c(
  "#009E73",  # 1 - brand green (first series, always)
  "#C475FD",  # 2 - lavender
  "#4467A3",  # 3 - blue
  "#BD8233",  # 4 - ochre
  "#AE3030",  # 5 - matte red (semantic anchor: bad/loss/error)
  "#2ABCCD",  # 6 - cyan
  "#954477",  # 7 - rose
  "#99B314"   # 8 - lime
)

# Columns: set these to your table's column names
FRACTION_DEFECTIVE     <- "Fraction Defective (p)"            # role: fraction_defective
PROBABILITY_ACCEPTANCE <- "Probability of Acceptance  Pa(p)"  # role: probability_acceptance
SAMPLING_PLAN          <- "Sampling Plan"                     # role: sample_plan

# Constants: quality levels of the contract
AQL  <- 0.02  # acceptable quality level
LTPD <- 0.08  # lot tolerance percent defective

# Data: replace this block with your own table, for example df <- read.csv("oc_curves.csv", check.names = FALSE)
# OC curves via binomial CDF — P(accept) = P(X <= c) where X ~ Bin(n, p)
set.seed(42)
p_seq <- seq(0, 0.15, length.out = 200)
plan_n <- c(50, 100, 150)
plan_c <- c(1, 2, 3)
plan_labels <- sprintf("n=%d, c=%d", plan_n, plan_c)

df <- tibble::tibble(
  !!FRACTION_DEFECTIVE     := rep(p_seq, times = length(plan_n)),
  !!PROBABILITY_ACCEPTANCE := unlist(Map(function(n, c) pbinom(c, size = n, prob = p_seq), plan_n, plan_c)),
  !!SAMPLING_PLAN          := rep(plan_labels, each = length(p_seq))
)

# Plot: reads only df and the constants above
df[[SAMPLING_PLAN]] <- factor(df[[SAMPLING_PLAN]], levels = unique(df[[SAMPLING_PLAN]]))

x_max <- max(df[[FRACTION_DEFECTIVE]], na.rm = TRUE) * 1.0133
y_max <- max(df[[PROBABILITY_ACCEPTANCE]], na.rm = TRUE) * 1.02

# Risk points on the middle (reference) plan, read off its curve in df
plan_levels <- levels(df[[SAMPLING_PLAN]])
ref_df  <- df[df[[SAMPLING_PLAN]] == plan_levels[ceiling(length(plan_levels) / 2)], ]
pa_aql  <- approx(ref_df[[FRACTION_DEFECTIVE]], ref_df[[PROBABILITY_ACCEPTANCE]], xout = AQL)$y
pa_ltpd <- approx(ref_df[[FRACTION_DEFECTIVE]], ref_df[[PROBABILITY_ACCEPTANCE]], xout = LTPD)$y

risk_df <- tibble::tibble(
  !!FRACTION_DEFECTIVE     := c(AQL,    LTPD),
  !!PROBABILITY_ACCEPTANCE := c(pa_aql, pa_ltpd)
)

title_text <- "curve-oc · r · ggplot2 · anyplot.ai"

p <- ggplot(df, aes(x = .data[[FRACTION_DEFECTIVE]], y = .data[[PROBABILITY_ACCEPTANCE]],
                    color = .data[[SAMPLING_PLAN]])) +
  # Shaded risk zones
  annotate("rect",
    xmin = 0,    xmax = AQL,
    ymin = 0,    ymax = 1,
    fill = IMPRINT_PALETTE[1], alpha = 0.07
  ) +
  annotate("rect",
    xmin = LTPD, xmax = x_max,
    ymin = 0,    ymax = 1,
    fill = IMPRINT_PALETTE[5], alpha = 0.07
  ) +
  # Vertical reference lines
  geom_vline(xintercept = AQL,  linetype = "dashed",
             color = IMPRINT_PALETTE[1], linewidth = 0.7, alpha = 0.9) +
  geom_vline(xintercept = LTPD, linetype = "dashed",
             color = IMPRINT_PALETTE[5], linewidth = 0.7, alpha = 0.9) +
  # OC curves
  geom_line(linewidth = 1.1) +
  # Risk marker points on the reference plan
  geom_point(data = risk_df,
             aes(x = .data[[FRACTION_DEFECTIVE]], y = .data[[PROBABILITY_ACCEPTANCE]]),
             color = INK, size = 3.5, shape = 16, inherit.aes = FALSE) +
  # AQL label
  annotate("text",
    x = AQL + 0.001, y = 0.05,
    label = "AQL\n2%", hjust = 0,
    color = IMPRINT_PALETTE[1], size = 3.0, fontface = "bold"
  ) +
  # LTPD label (above the curves' tail, clear of the axis and the risk point)
  annotate("text",
    x = LTPD + 0.001, y = 0.16,
    label = "LTPD\n8%", hjust = 0,
    color = IMPRINT_PALETTE[5], size = 3.0, fontface = "bold"
  ) +
  # Producer's risk annotation (Pa at AQL)
  # (alpha = the gap below certain acceptance, placed below the point in the empty tinted zone)
  annotate("text",
    x = 0.0008, y = pa_aql - 0.22,
    label = sprintf("Producer's\nrisk α = %.0f%%", (1 - pa_aql) * 100),
    hjust = 0, vjust = 1, lineheight = 0.95, color = INK_SOFT, size = 2.7
  ) +
  # Consumer's risk annotation (beta = Pa at LTPD)
  annotate("text",
    x = LTPD + 0.002, y = pa_ltpd + 0.36,
    label = sprintf("Consumer's risk β = %.0f%%\n(dot on the n=100 curve)", pa_ltpd * 100),
    hjust = 0, lineheight = 0.95, color = INK_SOFT, size = 2.9
  ) +
  scale_color_manual(values = IMPRINT_PALETTE) +
  scale_x_continuous(
    labels = scales::percent_format(accuracy = 1),
    limits = c(0, x_max),
    expand = c(0, 0)
  ) +
  scale_y_continuous(
    labels = scales::percent_format(accuracy = 1),
    limits = c(0, y_max),
    expand = c(0, 0)
  ) +
  labs(
    title = title_text,
    x     = FRACTION_DEFECTIVE,
    y     = PROBABILITY_ACCEPTANCE,
    color = SAMPLING_PLAN
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major  = element_line(color = scales::alpha(INK, 0.12), linewidth = 0.4),
    panel.grid.minor  = element_blank(),
    panel.border      = element_blank(),
    axis.line         = element_line(color = INK_SOFT, linewidth = 0.5),
    axis.ticks        = element_line(color = INK_SOFT, linewidth = 0.4),
    axis.title        = element_text(color = INK,      size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    plot.title        = element_text(color = INK,      size = 12, face = "plain",
                                     margin = margin(b = 8)),
    legend.background = element_rect(fill = ELEVATED_BG, color = INK_SOFT,
                                     linewidth = 0.4),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.title      = element_text(color = INK,      size = 10),
    legend.position   = "right",
    legend.margin     = margin(6, 8, 6, 8),
    plot.margin       = margin(14, 16, 12, 12)
  )

# Save (landscape: 3200 x 1800 px)
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)
