#' anyplot.ai
#' line-markers: Line Plot with Markers
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(tibble)
library(ragg)

# --- Theme tokens -----------------------------------------------------------
THEME    <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG  <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK      <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID     <- alpha(INK, 0.15)

# Imprint palette (see prompts/default-style-guide.md "Categorical Palette")
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
SHIFT    <- "Inspection Shift"    # role: x
DIAMETER <- c("Line A", "Line B") # role: y

# Data: replace this block with your own table, for example df <- read.csv("readings.csv", check.names = FALSE)
# Quality-control inspection: diameter readings (mm) of a machined part,
# sampled once per shift across two production lines.
set.seed(42)
shift  <- 1:16
line_a <- 24.98 + cumsum(rnorm(16, mean = 0, sd = 0.015)) +
  rnorm(16, mean = 0, sd = 0.01)
line_b <- 25.02 + cumsum(rnorm(16, mean = 0, sd = 0.015)) +
  rnorm(16, mean = 0, sd = 0.01)

df <- tibble(
  !!SHIFT       := shift,
  !!DIAMETER[1] := line_a,
  !!DIAMETER[2] := line_b
)

# Plot: reads only df and the constants above
long <- tidyr::pivot_longer(df, cols = all_of(DIAMETER), names_to = "series", values_to = "diameter")
long$series <- factor(long$series, levels = DIAMETER)

p <- ggplot(long, aes(x = .data[[SHIFT]], y = .data[["diameter"]],
                      color = .data[["series"]], shape = .data[["series"]])) +
  geom_line(linewidth = 1.0) +
  geom_point(size = 3.4) +
  scale_color_manual(values = IMPRINT_PALETTE) +
  scale_shape_manual(values = c(16, 17, 15, 18, 3, 4, 8, 7)) +
  scale_x_continuous(breaks = sort(unique(df[[SHIFT]]))) +
  labs(
    title = "line-markers · r · ggplot2 · anyplot.ai",
    x = SHIFT,
    y = "Part Diameter (mm)",
    color = "Production Line",
    shape = "Production Line"
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.y = element_line(color = GRID, linewidth = 0.3),
    panel.grid.major.x = element_blank(),
    panel.grid.minor   = element_blank(),
    axis.title         = element_text(color = INK, size = 10),
    axis.text          = element_text(color = INK_SOFT, size = 8),
    axis.ticks         = element_blank(),
    plot.title         = element_text(color = INK, size = 12, face = "plain", margin = margin(b = 4)),
    plot.margin        = margin(t = 6, r = 10, b = 6, l = 6),
    legend.position    = "top",
    legend.margin      = margin(t = 0, b = 0),
    legend.box.spacing = unit(2, "pt"),
    legend.title       = element_blank(),
    legend.text        = element_text(color = INK_SOFT, size = 8),
    legend.background  = element_rect(fill = PAGE_BG, color = NA),
    legend.key         = element_rect(fill = PAGE_BG, color = NA)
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
