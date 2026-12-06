#' anyplot.ai
#' spc-xbar-r: Statistical Process Control Chart (X-bar/R)
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(ragg)

# Theme tokens (Imprint palette + theme-adaptive chrome)
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)

IMPRINT_PALETTE <- c(
  "#009E73",  # 1 brand green  — in-control data
  "#C475FD",  # 2 lavender
  "#4467A3",  # 3 blue         — UCL / LCL lines
  "#BD8233",  # 4 ochre        — warning limits (+/-2 sigma)
  "#AE3030",  # 5 matte red    — out-of-control signal
  "#2ABCCD", "#954477", "#99B314"
)

# Constants: standard Shewhart factors for subgroups of n = 5
A2 <- 0.577
D3 <- 0.000
D4 <- 2.114
WARN_SHARE <- 2.0 / 3.0  # +/-2 sigma warning limit as a share of A2 * Rbar
ROLE_CL    <- "cl"       # reference-line roles
ROLE_BOUND <- "bound"
ROLE_WARN  <- "warn"
STATUS_IN  <- "In control"        # point status levels
STATUS_OOC <- "Out of control"

# Columns: set these to your table's column names
SAMPLE_ID     <- "Sample Number"                     # role: sample_id
SAMPLE_MEAN   <- "Sample mean (mm)"                  # role: sample_mean
SAMPLE_RANGE  <- "Sample range (mm)"                 # role: sample_range
UCL           <- "Upper control limit, X-bar (mm)"   # role: ucl
LCL           <- "Lower control limit, X-bar (mm)"   # role: lcl
CENTER_LINE   <- "Center line, X-bar (mm)"           # role: center_line

# Data: replace this block with your own table, for example df <- read.csv("samples.csv", check.names = FALSE)
# CNC shaft diameter (mm), subgroup size n = 5
set.seed(42)
n_obs     <- 5L
n_samples <- 30L

meas <- matrix(
  rnorm(n_samples * n_obs, mean = 25.0, sd = 0.080),
  nrow = n_samples, ncol = n_obs
)

# Inject assignable-cause events to demonstrate detection capability
meas[8,  ] <- meas[8,  ] + 0.300             # mean shift
meas[22, ] <- rnorm(n_obs, mean = 25.0, sd = 0.260)  # elevated range
meas[27, ] <- meas[27, ] + 0.285             # mean shift

xbar_obs <- rowMeans(meas)
rng_obs  <- apply(meas, 1L, function(row) max(row) - min(row))
xbar_bar <- mean(xbar_obs)
rbar     <- mean(rng_obs)

df <- tibble::tibble(
  !!SAMPLE_ID    := seq_len(n_samples),
  !!SAMPLE_MEAN  := xbar_obs,
  !!SAMPLE_RANGE := rng_obs,
  !!UCL          := xbar_bar + A2 * rbar,
  !!LCL          := xbar_bar - A2 * rbar,
  !!CENTER_LINE  := xbar_bar
)

# Plot: reads only df and the constants above
n_samples <- nrow(df)
xbar      <- df[[SAMPLE_MEAN]]
rng       <- df[[SAMPLE_RANGE]]
xbar_bar  <- df[[CENTER_LINE]][1L]
ucl_x     <- df[[UCL]][1L]
lcl_x     <- df[[LCL]][1L]
rbar      <- mean(rng)
half_x    <- ucl_x - xbar_bar
uwl_x     <- xbar_bar + WARN_SHARE * half_x  # +2 sigma warning
lwl_x     <- xbar_bar - WARN_SHARE * half_x  # -2 sigma warning

ucl_r <- D4 * rbar
lcl_r <- D3 * rbar  # = 0 for n <= 6

ooc_x <- xbar > ucl_x | xbar < lcl_x
ooc_r <- rng  > ucl_r

# Long-format data for faceting
CHART_X      <- "X-bar Chart (Shaft Diameter, mm)"
CHART_R      <- "R Chart (Sample Range, mm)"
CHART_LEVELS <- c(CHART_X, CHART_R)

df_all <- data.frame(
  sample_id = rep(df[[SAMPLE_ID]], 2L),
  value     = c(xbar, rng),
  status    = factor(
    ifelse(c(ooc_x, ooc_r), STATUS_OOC, STATUS_IN),
    levels = c(STATUS_IN, STATUS_OOC)
  ),
  chart = factor(
    c(rep(CHART_X, n_samples), rep(CHART_R, n_samples)),
    levels = CHART_LEVELS
  )
)

# Reference lines per facet (center line, bounds, warning limits)
ref_lines <- data.frame(
  chart = factor(c(
    rep(CHART_X, 5L), rep(CHART_R, 3L)
  ), levels = CHART_LEVELS),
  yval = c(xbar_bar, ucl_x, lcl_x, uwl_x, lwl_x,
            rbar, ucl_r, lcl_r),
  role = c(ROLE_CL, ROLE_BOUND, ROLE_BOUND, ROLE_WARN, ROLE_WARN,
           ROLE_CL, ROLE_BOUND, ROLE_BOUND)
)

# Right-side text annotations (UCL / +2σ / CL / LCL; skip -2σ — too close to LCL)
N_RIGHT   <- max(df[[SAMPLE_ID]]) + 2L
X_LIM_MAX <- max(df[[SAMPLE_ID]]) + 8L

ann_data <- data.frame(
  chart = factor(
    c(rep(CHART_X, 4L), rep(CHART_R, 3L)),
    levels = CHART_LEVELS
  ),
  x     = N_RIGHT,
  y     = c(ucl_x, uwl_x, xbar_bar, lcl_x, ucl_r, rbar, lcl_r),
  label = c(
    sprintf("UCL = %.3f", ucl_x),
    "+2σ",
    sprintf("CL = %.3f",  xbar_bar),
    sprintf("LCL = %.3f", lcl_x),
    sprintf("UCL = %.3f", ucl_r),
    sprintf("CL = %.3f",  rbar),
    sprintf("LCL = %.3f", lcl_r)
  )
)

# OOC callout annotations — label each flagged sample with its number
ooc_callouts <- df_all[df_all$status == STATUS_OOC, ]
ooc_callouts$label <- sprintf("n=%d", ooc_callouts$sample_id)

title_str <- "spc-xbar-r · r · ggplot2 · anyplot.ai"

p <- ggplot(df_all, aes(x = sample_id, y = value)) +
  # Center lines — solid neutral ink
  geom_hline(
    data      = ref_lines[ref_lines$role == ROLE_CL, ],
    aes(yintercept = yval),
    color     = INK, linewidth = 0.9, linetype = "solid"
  ) +
  # Control limits UCL / LCL — dashed blue
  geom_hline(
    data      = ref_lines[ref_lines$role == ROLE_BOUND, ],
    aes(yintercept = yval),
    color     = IMPRINT_PALETTE[3], linewidth = 0.7, linetype = "dashed"
  ) +
  # Warning limits +/-2 sigma — dotted ochre (X-bar chart only)
  geom_hline(
    data      = ref_lines[ref_lines$role == ROLE_WARN, ],
    aes(yintercept = yval),
    color     = IMPRINT_PALETTE[4], linewidth = 0.5, linetype = "dotted"
  ) +
  # Data line (always brand green)
  geom_line(color = IMPRINT_PALETTE[1], linewidth = 0.85, alpha = 0.85) +
  # Points colored and shaped by control status
  geom_point(aes(color = status, size = status, shape = status), alpha = 0.92) +
  scale_color_manual(
    values = c("In control" = IMPRINT_PALETTE[1], "Out of control" = IMPRINT_PALETTE[5]),
    name   = NULL
  ) +
  # Size and shape share the color scale's name and levels, so all three merge into one legend
  scale_size_manual(
    values = c("In control" = 2.0, "Out of control" = 3.5),
    name   = NULL
  ) +
  scale_shape_manual(
    values = c("In control" = 16L, "Out of control" = 18L),
    name   = NULL
  ) +
  # OOC callout labels — sample number above each flagged diamond
  geom_text(
    data     = ooc_callouts,
    aes(x = sample_id, y = value, label = label),
    color    = IMPRINT_PALETTE[5],
    size     = 2.5,
    vjust    = -1.4,
    fontface = "bold"
  ) +
  # Right-side limit annotations
  geom_label(
    data  = ann_data,
    aes(x = x, y = y, label = label),
    hjust = 0, size = 2.8, color = INK_SOFT,
    fill = PAGE_BG, linewidth = 0, border.colour = NA,
    label.padding = unit(0.15, "lines")
  ) +
  facet_wrap(~ chart, ncol = 1L, scales = "free_y") +
  scale_x_continuous(
    breaks = \(lim) pretty(range(df[[SAMPLE_ID]], na.rm = TRUE), n = 6L),
    limits = c(min(df[[SAMPLE_ID]]), X_LIM_MAX)
  ) +
  scale_y_continuous(expand = expansion(mult = c(0.08, 0.22))) +
  labs(x = SAMPLE_ID, y = NULL, title = title_str) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major  = element_line(color = GRID, linewidth = 0.25),
    panel.grid.major.x = element_blank(),
    panel.grid.minor  = element_blank(),
    panel.border      = element_rect(color = INK_SOFT, fill = NA, linewidth = 0.4),
    strip.background  = element_rect(fill = ELEVATED_BG, color = INK_SOFT, linewidth = 0.4),
    strip.text        = element_text(color = INK, size = 9, face = "bold",
                                     margin = margin(t = 4, b = 4)),
    axis.title.x      = element_text(color = INK, size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    legend.position   = "bottom",
    legend.background = element_rect(fill = ELEVATED_BG, color = INK_SOFT, linewidth = 0.3),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.key        = element_rect(fill = NA),
    plot.title        = element_text(color = INK, size = 12, face = "plain"),
    plot.margin       = margin(t = 14, r = 6, b = 10, l = 14)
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
