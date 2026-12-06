#' anyplot.ai
#' diagnostic-regression-panel: Regression Diagnostic Panel (Four-Plot Display)
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-09-05

library(ggplot2)
library(scales)
library(ragg)
library(gridExtra)

grDevices::pdf(NULL)  # null device so building text grobs pre-render doesn't leave a stray Rplots.pdf

# --- Theme tokens ------------------------------------------------------
THEME    <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG  <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK      <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")
ANYPLOT_AMBER <- "#DDCC77"

POINT_COLOR       <- IMPRINT_PALETTE[1]  # regular observations (brand green)
INFLUENTIAL_COLOR <- IMPRINT_PALETTE[5]  # top Cook's distance points (semantic: outlier/error -> red)
SMOOTH_COLOR      <- IMPRINT_PALETTE[3]  # LOWESS trend
CONTOUR_COLOR     <- ANYPLOT_AMBER       # Cook's distance contours (warning threshold)

# Constants
COOK_LEVELS <- c(0.5, 1.0)  # the conventional Cook's distance thresholds
N_LABELED   <- 3            # most influential observations named in every panel

# Columns: set these to your table's column names
FITTED        <- "Fitted Values ($/month)"  # role: fitted
RESIDUALS     <- "Residuals"                # role: residuals
STD_RESIDUALS <- "Standardized Residuals"   # role: std_residuals
LEVERAGE      <- "Leverage"                 # role: leverage
COOKS_D       <- "Cook's distance"          # role: cooks_d

# Data: replace this block with your own table, for example df <- read.csv("diagnostics.csv", check.names = FALSE)
# Apartment rent regressed on floor area, with a deliberately misspecified linear
# fit (the true relation has mild curvature and the noise scales with size) so the
# diagnostics show realistic non-linearity and heteroscedasticity.
set.seed(42)
n_obs <- 150
floor_area_m2 <- runif(n_obs, 35, 160)
monthly_rent <- 320 + 9.4 * floor_area_m2 + 0.028 * floor_area_m2^2 +
  rnorm(n_obs, mean = 0, sd = 25 + 0.9 * floor_area_m2)
model <- lm(monthly_rent ~ floor_area_m2)
df <- tibble::tibble(
  !!FITTED        := fitted(model),
  !!RESIDUALS     := resid(model),
  !!STD_RESIDUALS := rstandard(model),
  !!LEVERAGE      := hatvalues(model),
  !!COOKS_D       := cooks.distance(model)
)

# Plot: reads only df and the constants above
n_obs <- nrow(df)
n_labeled <- min(N_LABELED, n_obs)
df$obs_id <- seq_len(n_obs)
influential_ids <- df$obs_id[order(df[[COOKS_D]], decreasing = TRUE)][seq_len(n_labeled)]
df$sqrt_abs_std_resid <- sqrt(abs(df[[STD_RESIDUALS]]))
influential_points <- df[df$obs_id %in% influential_ids, ]

# Spread the index labels apart along each panel's x-axis, AND stack them at
# different heights (vjust) by rank — horizontal nudging alone isn't enough
# when two influential points have close fitted/leverage values (their x-nudges
# land near each other), so the perpendicular vjust offset guarantees the
# labels never visually cluster.
label_spread <- 0.09
influential_points$nudge_fitted <-
  (rank(influential_points[[FITTED]]) - (n_labeled + 1) / 2) *
  label_spread * diff(range(df[[FITTED]], na.rm = TRUE))
influential_points$nudge_leverage <-
  (rank(influential_points[[LEVERAGE]]) - (n_labeled + 1) / 2) *
  label_spread * diff(range(df[[LEVERAGE]], na.rm = TRUE))
influential_points$vjust_fitted <-
  -0.9 - (rank(influential_points[[FITTED]]) - 1) * 0.35
influential_points$vjust_leverage <-
  -0.9 - (rank(influential_points[[LEVERAGE]]) - 1) * 0.35

# --- Title -------------------------------------------------------------
title_text <- "diagnostic-regression-panel · r · ggplot2 · anyplot.ai"
title_fontsize <- if (nchar(title_text) > 67) round(12 * 67 / nchar(title_text)) else 12
title_fontsize <- max(title_fontsize, 8)

# --- Shared chrome -------------------------------------------------------
anyplot_theme <- theme_minimal(base_size = 7) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.minor  = element_blank(),
    panel.grid.major  = element_line(color = alpha(INK, 0.12), linewidth = 0.4),
    axis.line         = element_line(color = INK_SOFT, linewidth = 0.35),
    axis.ticks        = element_blank(),
    axis.title        = element_text(color = INK, size = 9),
    axis.text         = element_text(color = INK_SOFT, size = 7),
    plot.title        = element_text(color = INK, size = 10, face = "plain"),
    plot.margin       = margin(t = 10, r = 14, b = 8, l = 10),
    legend.position   = "none"
  )

point_size  <- 2.5
point_alpha <- 0.6

# --- Panel 1: Residuals vs Fitted --------------------------------------
p_resid_fitted <- ggplot(df, aes(x = .data[[FITTED]], y = .data[[RESIDUALS]])) +
  geom_hline(yintercept = 0, linetype = "dashed", color = INK_SOFT, linewidth = 0.4) +
  geom_point(color = POINT_COLOR, size = point_size, alpha = point_alpha) +
  geom_smooth(method = "loess", formula = y ~ x, se = FALSE,
              color = SMOOTH_COLOR, linewidth = 0.9) +
  geom_point(data = influential_points, color = INFLUENTIAL_COLOR, size = point_size + 0.6) +
  geom_text(data = influential_points,
            aes(x = .data[[FITTED]] + nudge_fitted, label = obs_id, vjust = vjust_fitted),
            color = INK, size = 2.8, fontface = "plain") +
  scale_y_continuous(expand = expansion(mult = c(0.05, 0.20))) +
  labs(title = "Residuals vs Fitted", x = FITTED, y = RESIDUALS) +
  anyplot_theme

# --- Panel 2: Normal Q-Q -------------------------------------------------
std_ok   <- !is.na(df[[STD_RESIDUALS]])
qq_order <- df$obs_id[std_ok][order(df[[STD_RESIDUALS]][std_ok])]
qq_data <- tibble::tibble(
  obs_id      = qq_order,
  theoretical = qnorm(ppoints(length(qq_order))),
  sample      = df[[STD_RESIDUALS]][qq_order]
)
qq_influential <- qq_data[qq_data$obs_id %in% influential_ids, ]
qq_influential$nudge_theoretical <-
  (rank(qq_influential$theoretical) - (nrow(qq_influential) + 1) / 2) *
  label_spread * diff(range(qq_data$theoretical))
qq_influential$vjust_theoretical <-
  -0.9 - (rank(qq_influential$theoretical) - 1) * 0.35

qq_probs      <- c(0.25, 0.75)
qq_slope      <- diff(quantile(qq_data$sample, qq_probs)) / diff(qnorm(qq_probs))
qq_intercept  <- quantile(qq_data$sample, qq_probs[1]) - qq_slope * qnorm(qq_probs[1])

p_qq <- ggplot(qq_data, aes(x = theoretical, y = sample)) +
  geom_abline(slope = qq_slope, intercept = qq_intercept,
              linetype = "dashed", color = INK_SOFT, linewidth = 0.4) +
  geom_point(color = POINT_COLOR, size = point_size, alpha = point_alpha) +
  geom_point(data = qq_influential, color = INFLUENTIAL_COLOR, size = point_size + 0.6) +
  geom_text(data = qq_influential,
            aes(x = theoretical + nudge_theoretical, label = obs_id, vjust = vjust_theoretical),
            color = INK, size = 2.8, fontface = "plain") +
  scale_y_continuous(expand = expansion(mult = c(0.05, 0.20))) +
  labs(title = "Normal Q-Q", x = "Theoretical Quantiles", y = STD_RESIDUALS) +
  anyplot_theme

# --- Panel 3: Scale-Location ---------------------------------------------
p_scale_location <- ggplot(df, aes(x = .data[[FITTED]], y = sqrt_abs_std_resid)) +
  geom_point(color = POINT_COLOR, size = point_size, alpha = point_alpha) +
  geom_smooth(method = "loess", formula = y ~ x, se = FALSE,
              color = SMOOTH_COLOR, linewidth = 0.9) +
  geom_point(data = influential_points, color = INFLUENTIAL_COLOR, size = point_size + 0.6) +
  geom_text(data = influential_points,
            aes(x = .data[[FITTED]] + nudge_fitted, label = obs_id, vjust = vjust_fitted),
            color = INK, size = 2.8, fontface = "plain") +
  scale_y_continuous(expand = expansion(mult = c(0.05, 0.20))) +
  labs(title = "Scale-Location", x = FITTED,
       y = bquote(sqrt(.(paste0("|", STD_RESIDUALS, "|"))))) +
  anyplot_theme

# --- Panel 4: Residuals vs Leverage (with Cook's distance contours) ------
# The hat values of a fitted model sum to its number of parameters.
p_params <- round(sum(df[[LEVERAGE]], na.rm = TRUE))
max_leverage <- max(df[[LEVERAGE]], na.rm = TRUE)
leverage_grid <- seq(max_leverage * 0.02, max_leverage * 1.15, length.out = 200)

# Every contour is a decreasing function of leverage, so its lowest value over
# the plotted range is reached at max leverage — the y-axis must extend at
# least that far or the contour is invisible. Size the axis off the stricter
# threshold so it's always visibly reachable, even though this widens the axis
# and shrinks the primary point cloud a bit.
cook_floor <- sqrt(max(COOK_LEVELS) * p_params * (1 - max_leverage) / max_leverage)
y_limit <- max(max(abs(df[[STD_RESIDUALS]]), na.rm = TRUE) * 1.3, cook_floor * 1.15)

# each sign/level combination is its own monotonic branch — sharing a group
# between the positive and negative halves of the same level would make
# geom_line zigzag between the two branches instead of drawing two curves
cook_contours <- expand.grid(leverage = leverage_grid, level = COOK_LEVELS, sign = c(1, -1))
cook_contours$std_residuals <-
  cook_contours$sign * sqrt(cook_contours$level * p_params * (1 - cook_contours$leverage) / cook_contours$leverage)
cook_contours$branch <- paste(cook_contours$level, cook_contours$sign)

# Place the labels close to max leverage (where each curve is lowest) so their
# required height stays near the axis's data-driven floor; staggering the
# leverage position also keeps the labels from colliding in x.
cook_labels <- data.frame(
  level    = COOK_LEVELS,
  leverage = max_leverage * seq(0.82, 1.00, length.out = length(COOK_LEVELS))
)
cook_labels$std_residuals <-
  sqrt(cook_labels$level * p_params * (1 - cook_labels$leverage) / cook_labels$leverage)
cook_labels$label <- sprintf("D=%.1f", cook_labels$level)
cook_labels <- cook_labels[cook_labels$std_residuals <= y_limit, ]

p_resid_leverage <- ggplot(df, aes(x = .data[[LEVERAGE]], y = .data[[STD_RESIDUALS]])) +
  geom_line(data = cook_contours, aes(x = leverage, y = std_residuals, group = branch),
            color = CONTOUR_COLOR, linetype = "dashed", linewidth = 0.6) +
  geom_text(data = cook_labels, aes(x = leverage, y = std_residuals, label = label),
            color = CONTOUR_COLOR, size = 2.6, hjust = 0.5, vjust = -1.0) +
  geom_hline(yintercept = 0, linetype = "dashed", color = INK_SOFT, linewidth = 0.4) +
  geom_point(color = POINT_COLOR, size = point_size, alpha = point_alpha) +
  geom_smooth(method = "loess", formula = y ~ x, se = FALSE,
              color = SMOOTH_COLOR, linewidth = 0.9) +
  geom_point(data = influential_points, color = INFLUENTIAL_COLOR, size = point_size + 0.6) +
  geom_text(data = influential_points,
            aes(x = .data[[LEVERAGE]] + nudge_leverage, label = obs_id, vjust = vjust_leverage),
            color = INK, size = 2.8, fontface = "plain") +
  coord_cartesian(xlim = range(df[[LEVERAGE]], na.rm = TRUE) * c(0.9, 1.1),
                  ylim = c(-y_limit, y_limit)) +
  labs(title = "Residuals vs Leverage", x = LEVERAGE, y = STD_RESIDUALS) +
  anyplot_theme

# --- Combine into a 2x2 grid with a shared title and legend caption ------
combined <- arrangeGrob(
  p_resid_fitted, p_qq, p_scale_location, p_resid_leverage,
  ncol = 2, nrow = 2,
  top = grid::textGrob(title_text, gp = grid::gpar(col = INK, fontsize = title_fontsize)),
  bottom = grid::textGrob(
    sprintf("Green = observation  ·  Red = top %d by Cook's distance  ·  Blue = LOESS trend\nAmber (panel 4) = Cook's distance contours at D=%s and D=%s",
            n_labeled, format(COOK_LEVELS[1], nsmall = 1), format(COOK_LEVELS[2], nsmall = 1)),
    gp = grid::gpar(col = INK_SOFT, fontsize = 8, lineheight = 1.3)
  )
)

# --- Save ----------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = combined,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400,
  bg       = PAGE_BG
)
