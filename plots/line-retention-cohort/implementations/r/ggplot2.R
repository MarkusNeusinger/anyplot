#' anyplot.ai
#' line-retention-cohort: User Retention Curve by Cohort
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-06-20

library(ggplot2)
library(scales)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"
GRID        <- scales::alpha(INK, 0.15)

# Imprint palette: all eight positions, one per cohort in order
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
TARGET_RETENTION <- 20  # the retention benchmark the spec suggests, in percent

# Columns: set these to your table's column names
WEEK        <- "Weeks Since Signup"  # role: time_period
RETENTION   <- "Retained Users (%)"  # role: retention_rate
COHORT      <- "Signup Cohort"       # role: cohort
COHORT_SIZE <- "Cohort size"         # role: cohort_size

# Data: replace this block with your own table, for example df <- read.csv("retention.csv", check.names = FALSE)
set.seed(42)
cohorts   <- c("Jan 2025", "Feb 2025", "Mar 2025", "Apr 2025")
n_users   <- c(1245L, 1387L, 1623L, 1891L)
floor_pct <- c(10.5, 12.5, 15.0, 18.0)
decay     <- c(0.26, 0.22, 0.18, 0.14)
weeks     <- 0:12
df <- do.call(rbind, lapply(seq_along(cohorts), function(i) {
  # Exponential decay toward a floor; week 0 = exactly 100%
  ret   <- floor_pct[i] + (100 - floor_pct[i]) * exp(-decay[i] * weeks)
  noise <- c(0, rnorm(length(weeks) - 1, 0, 0.7))
  tibble::tibble(
    !!WEEK        := weeks,
    !!RETENTION   := pmax(0, pmin(100, ret + noise)),
    !!COHORT      := cohorts[i],
    !!COHORT_SIZE := n_users[i]
  )
}))

# Plot: reads only df and the constants above
df[[COHORT]] <- factor(df[[COHORT]], levels = unique(df[[COHORT]]))
cohort_levels <- levels(df[[COHORT]])
n_cohorts     <- length(cohort_levels)

# Legend entries carry the cohort size, e.g. "Jan 2025 (n=1,245)"
sizes <- df[[COHORT_SIZE]][match(cohort_levels, df[[COHORT]])]
legend_labels <- setNames(
  paste0(cohort_levels, " (n=", format(sizes, big.mark = ","), ")"),
  cohort_levels
)

# Thinner lines for older cohorts, emphasis on recent ones
line_widths <- seq(0.55, 1.10, length.out = n_cohorts)

week_min    <- min(df[[WEEK]], na.rm = TRUE)
week_breaks <- seq(week_min, max(df[[WEEK]], na.rm = TRUE), by = 2)

p <- ggplot(df, aes(x = .data[[WEEK]], y = .data[[RETENTION]],
                    color = .data[[COHORT]], linewidth = .data[[COHORT]])) +
  # Retention benchmark reference, drawn behind the curves
  geom_hline(
    yintercept = TARGET_RETENTION,
    linetype   = "dashed",
    color      = INK_MUTED,
    linewidth  = 0.35
  ) +
  annotate(
    "text",
    x = week_min + 0.2, y = TARGET_RETENTION + 2.8,
    label    = sprintf("%d%% retention target", TARGET_RETENTION),
    color    = INK_MUTED,
    size     = 3.4,
    hjust    = 0,
    fontface = "italic"
  ) +
  geom_line(lineend = "round") +
  scale_color_manual(
    values = rep_len(IMPRINT_PALETTE, n_cohorts),
    labels = legend_labels,
    name   = COHORT
  ) +
  scale_linewidth_manual(
    values = line_widths,
    labels = legend_labels,
    name   = COHORT
  ) +
  scale_x_continuous(
    breaks = week_breaks,
    labels = paste0("Week ", week_breaks),
    expand = expansion(mult = c(0.02, 0.03))
  ) +
  scale_y_continuous(
    limits = c(0, 100),
    breaks = seq(0, 100, by = 20),
    labels = function(x) paste0(x, "%"),
    expand = expansion(mult = c(0.01, 0.03))
  ) +
  labs(
    title = "line-retention-cohort · r · ggplot2 · anyplot.ai",
    x     = WEEK,
    y     = RETENTION
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG,     color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG,     color = NA),
    panel.grid.major  = element_line(color = GRID,       linewidth = 0.3),
    panel.grid.minor  = element_blank(),
    panel.border      = element_blank(),
    axis.line         = element_line(color = INK_SOFT,   linewidth = 0.35),
    axis.title        = element_text(color = INK,        size = 10),
    axis.text         = element_text(color = INK_SOFT,   size = 8),
    plot.title        = element_text(color = INK,        size = 12, face = "bold"),
    legend.background = element_rect(fill = ELEVATED_BG, color = NA),
    legend.text       = element_text(color = INK_SOFT,   size = 8),
    legend.title      = element_text(color = INK,        size = 10),
    legend.position   = "right",
    legend.key.width  = unit(1.5, "cm"),
    plot.margin       = margin(15, 20, 10, 10)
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
