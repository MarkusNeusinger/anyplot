#' anyplot.ai
#' heatmap-rainflow: Rainflow Counting Matrix for Fatigue Analysis
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-03

library(ggplot2)
library(dplyr)
library(scales)
library(ragg)

set.seed(42)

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

# Data: synthetic rainflow counting results for a structural steel component
# Amplitude = half stress range (MPa), Mean = mean stress (MPa)
n_bins       <- 20
amp_centers  <- seq(5, 100, length.out = n_bins)
mean_centers <- seq(-40, 140, length.out = n_bins)

df <- expand.grid(amp_mpa = amp_centers, mean_mpa = mean_centers) %>%
  mutate(
    # Steeper amplitude decay + tighter Gaussian → concentrated hot-spot; noise is
    # multiplicative, so the expected count alone decides where bins fall to zero
    raw        = 3000 * exp(-amp_mpa / 15) * exp(-0.5 * ((mean_mpa - 60) / 25)^2),
    count      = as.integer(round(raw * exp(rnorm(n(), 0, 0.25)))),
    count_plot = if_else(count == 0L, NA_real_, as.double(count))
  ) %>%
  select(-raw)

# Contour threshold at 25% of peak to outline the dominant fatigue cycle zone
contour_at <- max(df$count, na.rm = TRUE) * 0.25

# Plot
title_str <- "heatmap-rainflow · r · ggplot2 · anyplot.ai"

p <- ggplot(df, aes(x = mean_mpa, y = amp_mpa, fill = count_plot)) +
  geom_tile() +
  geom_contour(aes(z = count), color = INK_SOFT, linewidth = 0.4,
               breaks = contour_at, alpha = 0.7) +
  scale_fill_gradientn(
    colours        = SEQ_FIELDS$colours,
    values         = SEQ_FIELDS$values,
    na.value       = PAGE_BG,
    name           = "Cycle Count",
    trans          = "sqrt",
    # low breaks as well, so the lower part of the bar, where most bins sit, is readable
    breaks         = function(lims) {
      b <- c(10, 100, pretty(lims, n = 4))
      sort(unique(b[b >= lims[1] & b <= lims[2]]))
    },
    labels        = scales::comma,
    guide          = guide_colorbar(
      barheight      = unit(10, "lines"),
      title.position = "top"
    )
  ) +
  scale_x_continuous(breaks = scales::pretty_breaks(n = 6)) +
  scale_y_continuous(breaks = scales::pretty_breaks(n = 6)) +
  labs(
    title = title_str,
    x     = "Mean Stress (MPa)",
    y     = "Stress Amplitude (MPa)"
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
