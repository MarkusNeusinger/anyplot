#' anyplot.ai
#' heatmap-loss-triangle: Actuarial Loss Development Triangle
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens (Imprint palette, theme-adaptive chrome)
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"
RED         <- "#AE3030"  # Imprint matte red: semantic anchor for projected / IBNR

# Imprint sequential ramp for fields (colored cells that fill the plot)
SEQ_FIELDS <- if (THEME == "light") {
  list(colours = c("#66E2B2", "#009E73", "#024582", "#351E45"), values = c(0, 0.369, 0.803, 1))
} else {
  list(colours = c("#404C02", "#009E73", "#CDD9FF"), values = c(0, 0.487, 1))
}

# Columns: set these to your table's column names
ACCIDENT_YEAR <- "Accident year"               # role: accident_year
DEV_PERIOD    <- "Development period (years)"  # role: development_period
CUMULATIVE    <- "Cumulative paid ($K)"        # role: cumulative_amount
IS_PROJECTED  <- "Projected"                   # role: is_projected

# Data: replace this block with your own table, for example df <- read.csv("triangle.csv", check.names = FALSE)
set.seed(42)
pct_paid  <- c(0.40, 0.65, 0.80, 0.88, 0.93, 0.96, 0.98, 0.990, 0.995, 1.000)
ultimates <- c(42.5, 38.2, 51.3, 47.8, 55.1, 49.6, 61.2, 57.4, 63.8, 68.5) * 1000
years     <- 2015:2024
grid      <- expand.grid(year = years, period = 1:10)
projected <- grid$period > (max(years) + 1 - grid$year)
expected  <- ultimates[match(grid$year, years)] * pct_paid[grid$period]
df <- tibble::tibble(
  !!ACCIDENT_YEAR := grid$year,
  !!DEV_PERIOD    := grid$period,
  !!CUMULATIVE    := round(ifelse(projected, expected, expected * runif(nrow(grid), 0.998, 1.002))),
  !!IS_PROJECTED  := projected
)

# Plot: reads only df and the constants above
ATA_ROW <- "ATA factor"
ay_levels <- c(as.character(sort(unique(df[[ACCIDENT_YEAR]]))), ATA_ROW)
periods   <- sort(unique(df[[DEV_PERIOD]]))

# Volume-weighted age-to-age factors from the observed cells where both periods are observed
ata <- sapply(periods[-1], function(p) {
  now  <- df[df[[DEV_PERIOD]] == p & !df[[IS_PROJECTED]], ]
  prev <- df[df[[DEV_PERIOD]] == p - 1 & df[[ACCIDENT_YEAR]] %in% now[[ACCIDENT_YEAR]], ]
  sum(now[[CUMULATIVE]]) / sum(prev[[CUMULATIVE]])
})
df_ata <- tibble::tibble(
  ay    = factor(ATA_ROW, levels = ay_levels),
  dev   = factor(periods[-1], levels = periods),
  label = sprintf("×%.3f", ata)
)
df_ata_bg <- tibble::tibble(ay = factor(ATA_ROW, levels = ay_levels), dev = factor(periods, levels = periods))

REGION_ACTUAL    <- "Actual (observed)"
REGION_PROJECTED <- "Projected (IBNR)"
ramp  <- scales::gradient_n_pal(SEQ_FIELDS$colours, SEQ_FIELDS$values)
rng   <- range(df[[CUMULATIVE]])
df <- df |>
  mutate(
    ay     = factor(as.character(.data[[ACCIDENT_YEAR]]), levels = ay_levels),
    dev    = factor(.data[[DEV_PERIOD]], levels = periods),
    region = factor(ifelse(.data[[IS_PROJECTED]], REGION_PROJECTED, REGION_ACTUAL),
                    levels = c(REGION_ACTUAL, REGION_PROJECTED)),
    label  = format(.data[[CUMULATIVE]], big.mark = ","),
    # cell text flips between dark and light ink by the luminance of the cell color
    # the projected tint (25 % red) is blended in before the luminance is taken
    lum    = colSums((
      sweep(grDevices::col2rgb(ramp((.data[[CUMULATIVE]] - rng[1]) / diff(rng))), 2, ifelse(.data[[IS_PROJECTED]], 0.75, 1), `*`) +
        outer(grDevices::col2rgb(RED)[, 1], ifelse(.data[[IS_PROJECTED]], 0.25, 0))
    ) * c(0.2126, 0.7152, 0.0722)) / 255,
    ink    = ifelse(lum > 0.45, "#1A1A17", "#FFFFFF")
  )

p <- ggplot(df, aes(x = dev, y = ay)) +
  # ATA factor row: elevated background
  geom_tile(data = df_ata_bg, fill = ELEVATED_BG, color = INK_SOFT, linewidth = 0.1) +
  # Triangle: fill encodes the cumulative amount, border marks the region
  geom_tile(aes(fill = .data[[CUMULATIVE]], color = region, linewidth = region)) +
  # Projected cells: translucent red tint over the ramp color
  geom_tile(data = filter(df, .data[[IS_PROJECTED]]), fill = "#AE303040", color = NA) +
  geom_text(aes(label = label, color = NULL), color = df$ink, size = 2.7, fontface = "bold") +
  geom_text(data = df_ata, aes(label = label), color = INK_SOFT, size = 2.5) +
  scale_fill_gradientn(
    colours = SEQ_FIELDS$colours, values = SEQ_FIELDS$values,
    labels  = function(x) format(x, big.mark = ","),
    breaks  = scales::breaks_pretty(3),
    guide   = guide_colourbar(order = 1, theme = theme(legend.key.width = unit(3.2, "cm")))
  ) +
  scale_color_manual(
    drop   = FALSE,
    values = setNames(c(INK_SOFT, RED), c(REGION_ACTUAL, REGION_PROJECTED)),
    guide  = guide_legend(order = 2, nrow = 2, override.aes = list(
      fill = c(ramp(0.5), scales::col_mix(ramp(0.5), RED, 0.25)), linewidth = c(0.4, 1.0)))
  ) +
  scale_linewidth_manual(
    values = setNames(c(0.15, 0.7), c(REGION_ACTUAL, REGION_PROJECTED)),
    guide  = "none"
  ) +
  # Oldest accident year at the top, ATA row at the bottom
  scale_y_discrete(limits = rev(ay_levels)) +
  scale_x_discrete(position = "top") +
  labs(
    title = "heatmap-loss-triangle · r · ggplot2 · anyplot.ai",
    x     = DEV_PERIOD,
    y     = ACCIDENT_YEAR,
    fill  = CUMULATIVE,
    color = NULL
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid        = element_blank(),
    axis.title        = element_text(color = INK, size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    plot.title        = element_text(color = INK, size = 12, face = "bold"),
    legend.background = element_rect(fill = ELEVATED_BG, color = INK_SOFT, linewidth = 0.3),
    legend.key        = element_rect(fill = NA, color = NA),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.title      = element_text(color = INK, size = 9),
    legend.position   = "bottom",
    legend.box        = "horizontal",
    plot.margin       = margin(t = 10, r = 10, b = 10, l = 10)
  )

# Save: square canvas (2400 x 2400 px at 400 dpi)
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)
