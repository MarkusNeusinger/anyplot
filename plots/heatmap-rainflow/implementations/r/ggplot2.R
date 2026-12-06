#' anyplot.ai
#' heatmap-rainflow: Rainflow Counting Matrix for Fatigue Analysis
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-03

library(ggplot2)
library(dplyr)
library(scales)
library(ragg)


# Theme tokens (Imprint palette, theme-adaptive chrome)
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint sequential ramp for fields (filled cells), low -> high, per theme
SEQ_FIELDS <- if (THEME == "light") {
  list(colours = c("#66E2B2", "#009E73", "#024582", "#351E45"), values = c(0, 0.369, 0.803, 1))
} else {
  list(colours = c("#404C02", "#009E73", "#CDD9FF"), values = c(0, 0.487, 1))
}

# Columns: set these to your table's column names
AMPLITUDE <- "Stress Amplitude (MPa)"  # role: amplitude
MEAN      <- "Mean Stress (MPa)"       # role: mean
COUNT     <- "Cycle Count"             # role: count

# Data: synthetic rainflow counting results for a structural steel component
# (amplitude = half stress range, mean = mean stress), 20 x 20 bins;
# replace this block with your own table, for example df <- read.csv("rainflow.csv", check.names = FALSE)
set.seed(42)
grid <- expand.grid(amp = seq(5, 100, length.out = 20), mean = seq(-40, 140, length.out = 20))
# Multiplicative noise lets the expected count alone decide where bins fall to zero
expected <- 3000 * exp(-grid$amp / 15) * exp(-0.5 * ((grid$mean - 60) / 25)^2)
df <- tibble::tibble(
  !!AMPLITUDE := grid$amp,
  !!MEAN      := grid$mean,
  !!COUNT     := as.integer(round(expected * exp(rnorm(nrow(grid), 0, 0.25))))
)

# Plot: reads only df and the constants above
# Zero-count bins become NA so they draw in the page color
df <- df |> mutate(count_plot = if_else(.data[[COUNT]] == 0L, NA_real_, as.double(.data[[COUNT]])))
# Contour at 25% of the peak outlines the dominant fatigue cycle zone
contour_at <- max(df[[COUNT]], na.rm = TRUE) * 0.25
title_str <- "heatmap-rainflow · r · ggplot2 · anyplot.ai"

p <- ggplot(df, aes(x = .data[[MEAN]], y = .data[[AMPLITUDE]], fill = count_plot)) +
  geom_tile() +
  geom_contour(aes(z = .data[[COUNT]]), color = INK_SOFT, linewidth = 0.4,
               breaks = contour_at, alpha = 0.7) +
  scale_fill_gradientn(
    colours        = SEQ_FIELDS$colours,
    values         = SEQ_FIELDS$values,
    na.value       = PAGE_BG,
    name           = COUNT,
    trans          = "log10",
    # decade breaks, so rare and frequent bins can be read off the bar
    breaks         = function(lims) {
      b <- 10^seq(0, ceiling(log10(lims[2])))
      b[b >= lims[1] & b <= lims[2]]
    },
    labels         = scales::comma,
    guide          = guide_colorbar(
      barheight      = unit(10, "lines"),
      title.position = "top"
    )
  ) +
  scale_x_continuous(breaks = scales::pretty_breaks(n = 6)) +
  scale_y_continuous(breaks = scales::pretty_breaks(n = 6)) +
  labs(
    title = title_str,
    x     = MEAN,
    y     = AMPLITUDE
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG,     color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG,     color = NA),
    panel.grid        = element_blank(),
    panel.border      = element_blank(),
    axis.line         = element_line(color = INK_SOFT,   linewidth = 0.5),
    axis.title        = element_text(color = INK,        size = 10),
    axis.text         = element_text(color = INK_SOFT,   size = 8),
    plot.title        = element_text(color = INK,        size = 12, hjust = 0.5),
    legend.background = element_rect(fill = ELEVATED_BG, color = NA),
    legend.text       = element_text(color = INK_SOFT,   size = 8),
    legend.title      = element_text(color = INK,        size = 10),
    plot.margin       = margin(20, 20, 20, 20)
  )

# Save
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)
