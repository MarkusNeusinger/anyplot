#' anyplot.ai
#' line-impurity-comparison: Gini Impurity vs Entropy Comparison
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-11-27

library(ggplot2)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint palette — Gini gets brand green (pos 1), Entropy gets lavender (pos 2)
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

# Columns: set these to your table's column names
P        <- "Probability p"                    # role: p
IMPURITY <- "Impurity (normalized to [0, 1])"  # role: extra
METRIC   <- "Splitting Criterion"              # role: extra

# Data: replace this block with your own table, for example df <- read.csv("impurity.csv", check.names = FALSE)
set.seed(42)
p_vals <- seq(0, 1, length.out = 100)
gini_vals <- 2 * p_vals * (1 - p_vals)
# Entropy is 0 at the boundaries by convention (lim p->0 of p*log2(p) = 0)
entropy_vals <- ifelse(
    p_vals == 0 | p_vals == 1,
    0,
    -p_vals * log2(p_vals) - (1 - p_vals) * log2(1 - p_vals)
)
metric_names <- c("Gini", "Entropy")
df <- tibble::tibble(
    !!P        := rep(p_vals, 2),
    !!IMPURITY := c(gini_vals, entropy_vals),
    !!METRIC   := factor(rep(metric_names, each = length(p_vals)), levels = metric_names)
)

# Plot
# Legend entries set as mathematics (plotmath), in the factor order of the metric column
LEGEND_LABELS <- c(
    expression(paste("Gini: ", 2 * p * (1 - p))),
    expression(paste("Entropy: ", -p * log[2](p) - (1 - p) * log[2](1 - p)))
)
plot_title <- "line-impurity-comparison · r · ggplot2 · anyplot.ai"

peak_y <- max(df[[IMPURITY]], na.rm = TRUE)
peak_x <- mean(range(df[[P]]))  # both curves are symmetric, so the peak sits mid-range

p_plot <- ggplot(
    df,
    aes(x = .data[[P]], y = .data[[IMPURITY]], color = .data[[METRIC]], linetype = .data[[METRIC]])
) +
    geom_area(aes(fill = .data[[METRIC]]), color = NA, alpha = 0.08, position = "identity", show.legend = FALSE) +
    geom_line(linewidth = 1.2) +
    annotate(
        "segment",
        x         = peak_x,
        xend      = peak_x,
        y         = 0,
        yend      = peak_y * 1.04,
        color     = INK_SOFT,
        linewidth = 0.4,
        linetype  = "dotted"
    ) +
    annotate(
        "text",
        x     = peak_x,
        y     = peak_y * 1.09,
        label = "p = 0.5 (max impurity)",
        color = INK_SOFT,
        size  = 3.5,
        hjust = 0.5
    ) +
    scale_color_manual(name = METRIC, labels = LEGEND_LABELS, values = IMPRINT_PALETTE) +
    scale_fill_manual(values = IMPRINT_PALETTE, guide = "none") +
    scale_linetype_manual(name = METRIC, labels = LEGEND_LABELS, values = c("solid", "dashed")) +
    scale_x_continuous(breaks = seq(0, 1, 0.25), labels = c("0", "0.25", "0.5", "0.75", "1")) +
    scale_y_continuous(breaks = seq(0, 1, 0.25), limits = c(0, peak_y * 1.14)) +
    labs(title = plot_title, x = P, y = IMPURITY) +
    theme_minimal(base_size = 8) +
    theme(
        plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
        panel.background   = element_rect(fill = PAGE_BG, color = NA),
        panel.grid.major   = element_line(
            color     = adjustcolor(INK_SOFT, alpha.f = 0.25),
            linewidth = 0.3
        ),
        panel.grid.major.x = element_blank(),
        panel.grid.minor   = element_blank(),
        axis.line          = element_line(color = INK_SOFT, linewidth = 0.4),
        axis.title         = element_text(color = INK,      size = 10),
        axis.text          = element_text(color = INK_SOFT, size = 8),
        plot.title         = element_text(color = INK,      size = 12, hjust = 0),
        legend.background  = element_rect(
            fill      = ELEVATED_BG,
            color     = adjustcolor(INK_SOFT, alpha.f = 0.4),
            linewidth = 0.3
        ),
        legend.text        = element_text(color = INK_SOFT, size = 8),
        legend.title       = element_text(color = INK,      size = 10),
        legend.position    = "bottom",
        legend.key         = element_rect(fill = PAGE_BG, color = NA),
        plot.margin        = unit(c(0.5, 0.5, 0.3, 0.5), "cm")
    )

# Save
ggsave(
    filename = sprintf("plot-%s.png", THEME),
    plot     = p_plot,
    device   = ragg::agg_png,
    width    = 8,
    height   = 4.5,
    units    = "in",
    dpi      = 400
)
