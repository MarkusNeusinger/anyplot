#' anyplot.ai
#' horizon-basic: Horizon Chart
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-08-19

library(ggplot2)
library(dplyr)
library(tidyr)
library(ragg)

# --- Theme tokens -------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint palette (all eight positions, canonical order)
IMPRINT <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
             "#AE3030", "#2ABCCD", "#954477", "#99B314")
# Imprint diverging endpoints (red <-> midpoint <-> blue) -- used here as two
# sequential ramps (midpoint -> red, midpoint -> blue) so each horizon band
# gets a progressively more saturated color with magnitude.
IMPRINT_DIV_LOW  <- IMPRINT[5]
IMPRINT_DIV_HIGH <- IMPRINT[3]

# Constants
N_BANDS <- 3 # fold width -- anyplot.ai default 2-4 bands

# Columns: set these to your table's column names
DATE   <- "Date"           # role: date
VALUE  <- "Deviation (pp)" # role: value
SERIES <- "Server"         # role: series

# Data: replace this block with your own table, for example df <- read.csv("load.csv", check.names = FALSE)
# CPU load deviation (percentage points) from each server's 7-day rolling
# baseline, sampled hourly. Mean-centered per server so 0 = "typical load".
set.seed(42)
timestamps <- seq(as.POSIXct("2026-06-01", tz = "UTC"), by = "hour", length.out = 168)
servers <- c(
  "web-01", "web-02", "web-03", "web-04",
  "api-01", "api-02", "api-03",
  "db-01", "db-02", "cache-01"
)
df <- bind_rows(lapply(servers, function(server) {
  n        <- length(timestamps)
  drift    <- cumsum(rnorm(n, 0, 0.12))
  seasonal <- sin(seq_len(n) / 24 * 2 * pi + runif(1, 0, 2 * pi)) * runif(1, 0.6, 1.6)
  noise    <- rnorm(n, 0, 0.25)
  raw      <- drift * 0.3 + seasonal + noise
  tibble::tibble(
    !!DATE   := timestamps,
    !!SERIES := server,
    !!VALUE  := raw - mean(raw)
  )
}))

# Plot: reads only df and the constants above
# --- Fold into horizon bands ----------------------------------------------
# Each band re-uses the same [0, band_size] vertical space; magnitude beyond
# a band spills into the next one, drawn on top in a darker shade. Negative
# deviations are mirrored (abs value) into their own red-shaded bands so the
# whole panel stays a single band_size tall regardless of sign.
band_size <- max(abs(df[[VALUE]]), na.rm = TRUE) / N_BANDS

fold_bands <- function(magnitude) {
  sapply(seq_len(N_BANDS), function(k) {
    top     <- k * band_size
    clipped <- pmin(pmax(magnitude, 0), top)
    pmax(clipped - (k - 1) * band_size, 0)
  })
}

pos_bands <- as_tibble(fold_bands(pmax(df[[VALUE]], 0)), .name_repair = ~ paste0("pos_", seq_len(N_BANDS)))
neg_bands <- as_tibble(fold_bands(pmax(-df[[VALUE]], 0)), .name_repair = ~ paste0("neg_", seq_len(N_BANDS)))

tiers <- c(paste0("neg_", seq_len(N_BANDS)), paste0("pos_", seq_len(N_BANDS)))

folded_df <- bind_cols(df %>% select(all_of(c(DATE, SERIES))), pos_bands, neg_bands) %>%
  pivot_longer(
    cols      = all_of(tiers),
    names_to  = "tier",
    values_to = "folded"
  ) %>%
  mutate(
    !!SERIES := factor(.data[[SERIES]], levels = unique(df[[SERIES]])),
    # Draw order (ascending): widest/lightest band first, narrowest/darkest last.
    tier = factor(tier, levels = tiers)
  ) %>%
  arrange(.data[[SERIES]], tier, .data[[DATE]])

pos_colors <- grDevices::colorRampPalette(c(PAGE_BG, IMPRINT_DIV_HIGH))(N_BANDS + 1)[-1]
neg_colors <- grDevices::colorRampPalette(c(PAGE_BG, IMPRINT_DIV_LOW))(N_BANDS + 1)[-1]
tier_colors <- setNames(c(neg_colors, pos_colors), tiers)

# --- Title (fontsize scales with title length, see plot-generator.md) -----
plot_title  <- "Server Load Deviation · horizon-basic · r · ggplot2 · anyplot.ai"
title_ratio <- if (nchar(plot_title) > 67) 67 / nchar(plot_title) else 1.0
title_size  <- max(8, round(12 * title_ratio))

# Numeric band-boundary key for the caption, e.g. "1.2 / 2.4 / 3.6 pp".
band_bounds  <- round(seq_len(N_BANDS) * band_size, 1)
plot_caption <- sprintf(
  "Band color intensity = deviation magnitude (bounds %s pp) · blue = above baseline · red = below baseline",
  paste(band_bounds, collapse = " / ")
)

# Plot
p <- ggplot(folded_df, aes(x = .data[[DATE]], y = folded, fill = tier, group = tier)) +
  geom_area(position = "identity") +
  facet_wrap(vars(.data[[SERIES]]), ncol = 1, strip.position = "left") +
  scale_fill_manual(values = tier_colors, guide = "none") +
  scale_x_datetime(date_breaks = "1 day", date_labels = "%b %d", expand = c(0, 0)) +
  scale_y_continuous(expand = c(0, 0)) +
  labs(
    title   = plot_title,
    x       = DATE,
    y       = VALUE,
    caption = plot_caption
  ) +
  theme_minimal(base_size = 7) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid        = element_blank(),
    panel.spacing.y   = unit(1.5, "pt"),
    strip.background  = element_blank(),
    strip.placement   = "outside",
    strip.text.y.left = element_text(color = INK_SOFT, size = 10, angle = 0, hjust = 1),
    axis.title.x      = element_text(color = INK, size = 10),
    axis.title.y      = element_text(color = INK, size = 10),
    axis.text.x       = element_text(color = INK_SOFT, size = 9),
    axis.text.y       = element_blank(),
    axis.ticks.y      = element_blank(),
    axis.ticks.x      = element_line(color = INK_SOFT, linewidth = 0.3),
    axis.line.x       = element_line(color = INK_SOFT, linewidth = 0.3),
    plot.title        = element_text(color = INK, size = title_size, face = "bold"),
    plot.caption      = element_text(color = INK_SOFT, size = 8, hjust = 0)
  )

# --- Save -------------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)
