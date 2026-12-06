#' anyplot.ai
#' curve-bias-variance-tradeoff: Bias-Variance Tradeoff Curve
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-11-26

library(ggplot2)
library(ragg)

# --- Theme tokens ---
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"
GRID        <- alpha(INK, 0.15)  # INK at 15 %, the style guide's grid tone

IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
COMPLEXITY  <- "Model Complexity"    # role: model_complexity
BIAS_SQ     <- "Bias²"               # role: bias_squared
VARIANCE    <- "Variance"            # role: variance
IRREDUCIBLE <- "Irreducible Error"   # role: irreducible_error
TOTAL       <- "Total Error"         # role: total_error
ERROR       <- "Prediction Error"    # role: extra

# Data: replace this block with your own table, for example df <- read.csv("errors.csv", check.names = FALSE)
n          <- 100
complexity <- seq(1, 10, length.out = n)
bias_sq    <- 0.70 * exp(-0.5 * (complexity - 1))
var_part   <- 0.70 * exp(-0.5 * (10 - complexity))
noise      <- rep(0.15, n)
df <- tibble::tibble(
    !!COMPLEXITY  := complexity,
    !!BIAS_SQ     := bias_sq,
    !!VARIANCE    := var_part,
    !!IRREDUCIBLE := noise,
    !!TOTAL       := bias_sq + var_part + noise
)

# Plot: reads only df and the constants above
components <- c(BIAS_SQ, VARIANCE, TOTAL, IRREDUCIBLE)
df_long <- tidyr::pivot_longer(df, cols = all_of(components),
                               names_to = "component", values_to = ERROR)
df_long$component <- factor(df_long$component, levels = components)

x_lo <- min(df[[COMPLEXITY]], na.rm = TRUE)
x_hi <- max(df[[COMPLEXITY]], na.rm = TRUE)
x_span <- x_hi - x_lo
optimal_idx <- which.min(df[[TOTAL]])
optimal_x   <- df[[COMPLEXITY]][optimal_idx]
optimal_y   <- df[[TOTAL]][optimal_idx]
y_top       <- max(df[[TOTAL]], na.rm = TRUE)

# Direct curve labels: x as a share of the axis, y just off each curve
at_x <- function(share, col) df[[col]][which.min(abs(df[[COMPLEXITY]] - (x_lo + share * x_span)))]
bias_ann_x <- x_lo + 0.211 * x_span
var_ann_x  <- x_lo + 0.911 * x_span
tot_ann_x  <- x_lo + 0.356 * x_span
bias_ann_y <- at_x(0.211, BIAS_SQ) + 0.07
var_ann_y  <- at_x(0.911, VARIANCE) - 0.15
tot_ann_y  <- at_x(0.356, TOTAL) + 0.12

curve_colors    <- setNames(IMPRINT_PALETTE[seq_along(components)], components)
curve_linetypes <- setNames(c("solid", "longdash", "solid", "dotted"), components)
curve_lwidths   <- setNames(c(1.0, 1.0, 1.7, 0.9), components)

title_str <- "curve-bias-variance-tradeoff · r · ggplot2 · anyplot.ai"

p <- ggplot(df_long,
            aes(x = .data[[COMPLEXITY]], y = .data[[ERROR]],
                color = component, linetype = component,
                linewidth = component)) +
    annotate("rect", xmin = x_lo, xmax = optimal_x,
             ymin = -Inf, ymax = Inf, fill = "#009E73", alpha = 0.05) +
    annotate("rect", xmin = optimal_x, xmax = x_hi,
             ymin = -Inf, ymax = Inf, fill = "#AE3030", alpha = 0.05) +
    geom_vline(xintercept = optimal_x, color = INK_SOFT,
               linetype = "dashed", linewidth = 0.5) +
    geom_line() +
    scale_color_manual(values = curve_colors) +
    scale_linetype_manual(values = curve_linetypes) +
    scale_linewidth_manual(values = curve_lwidths) +
    annotate("text", x = (x_lo + optimal_x) / 2, y = y_top,
             label = "Underfitting", color = INK_MUTED, size = 3.0) +
    annotate("text", x = (optimal_x + x_hi) / 2, y = y_top,
             label = "Overfitting", color = INK_MUTED, size = 3.0) +
    annotate("text", x = optimal_x + 0.2, y = optimal_y - 0.04,
             label = "Optimal", color = INK_SOFT, size = 2.8, hjust = 0) +
    annotate("text", x = bias_ann_x, y = bias_ann_y,
             label = BIAS_SQ, color = IMPRINT_PALETTE[1],
             size = 3.2, hjust = 0, fontface = "bold") +
    annotate("text", x = var_ann_x, y = var_ann_y,
             label = VARIANCE, color = IMPRINT_PALETTE[2],
             size = 3.2, hjust = 0.5, fontface = "bold") +
    annotate("text", x = tot_ann_x, y = tot_ann_y,
             label = TOTAL, color = IMPRINT_PALETTE[3],
             size = 3.0, hjust = 0.5, fontface = "bold") +
    annotate("text", x = x_lo + 0.8 * x_span,
             y = min(df[[IRREDUCIBLE]], na.rm = TRUE) - 0.05,
             label = IRREDUCIBLE, color = IMPRINT_PALETTE[4],
             size = 2.8, hjust = 0.5) +
    scale_x_continuous(
        breaks = c(x_lo, optimal_x, x_hi),
        labels = c("Low", "Optimal", "High"),
        expand = c(0.02, 0)
    ) +
    scale_y_continuous(expand = c(0.02, 0)) +
    labs(
        title    = title_str,
        subtitle = sprintf("%s = %s + %s + %s", TOTAL, BIAS_SQ, VARIANCE, IRREDUCIBLE),
        x        = COMPLEXITY,
        y        = ERROR
    ) +
    theme_minimal(base_size = 8) +
    theme(
        plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
        panel.background   = element_rect(fill = PAGE_BG, color = NA),
        panel.grid.major.y = element_line(color = GRID, linewidth = 0.3),
        panel.grid.major.x = element_blank(),
        panel.grid.minor   = element_blank(),
        panel.border       = element_blank(),
        axis.title         = element_text(color = INK, size = 10),
        axis.text          = element_text(color = INK_SOFT, size = 8),
        axis.line          = element_line(color = INK_SOFT, linewidth = 0.4),
        plot.title         = element_text(color = INK, size = 12, face = "bold"),
        plot.subtitle      = element_text(color = INK_MUTED, size = 8),
        legend.position    = "none",
        plot.margin        = margin(15, 20, 15, 15)
    )

# --- Save ---
ggsave(
    filename = sprintf("plot-%s.png", THEME),
    plot     = p,
    device   = ragg::agg_png,
    width    = 8,
    height   = 4.5,
    units    = "in",
    dpi      = 400
)
