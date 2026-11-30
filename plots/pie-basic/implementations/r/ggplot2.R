#' anyplot.ai
#' pie-basic: Basic Pie Chart
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-05-28

library(ggplot2)
library(dplyr)
library(ragg)

THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

IMPRINT_PALETTE <- c(
  "#009E73", "#C475FD", "#4467A3", "#BD8233",
  "#AE3030", "#2ABCCD", "#954477", "#99B314"
)

# Annual budget allocation by department (millions USD)
budget <- tibble::tibble(
  department = c("R&D", "Marketing", "Operations", "Sales", "HR", "IT"),
  amount     = c(32, 22, 18, 14, 10, 4)
)

budget <- budget |>
  arrange(desc(amount)) |>
  mutate(
    department = factor(department, levels = department),
    pct        = amount / sum(amount) * 100
  )

# Slice geometry in plain cartesian space: angle runs clockwise from 12 o'clock.
# The largest slice (R&D, 32%) is exploded by translating it along its bisector,
# so its radius stays that of the other slices.
EXPLODE_SHIFT <- 0.07
LABEL_INSIDE  <- 0.62
LABEL_OUTSIDE <- 1.13
ARC_STEPS     <- 60

budget <- budget |>
  mutate(
    frac_hi = cumsum(amount) / sum(amount),
    frac_lo = frac_hi - amount / sum(amount),
    theta   = 2 * pi * (frac_lo + frac_hi) / 2,
    shift   = if_else(department == levels(department)[1], EXPLODE_SHIFT, 0),
    inside  = pct >= 5,
    lab_r   = if_else(inside, LABEL_INSIDE, LABEL_OUTSIDE),
    lab_x   = lab_r * sin(theta) + shift * sin(theta),
    lab_y   = lab_r * cos(theta) + shift * cos(theta),
    label   = sprintf("%.0f%%", pct)
  )

slice_outline <- function(lo, hi, shift) {
  t <- 2 * pi * seq(lo, hi, length.out = ARC_STEPS)
  th <- 2 * pi * (lo + hi) / 2
  tibble::tibble(
    x = c(0, sin(t)) + shift * sin(th),
    y = c(0, cos(t)) + shift * cos(th)
  )
}

polygons <- budget |>
  rowwise() |>
  reframe(department = department, slice_outline(frac_lo, frac_hi, shift))

palette_named <- setNames(
  IMPRINT_PALETTE[seq_len(nrow(budget))],
  levels(budget$department)
)

p <- ggplot() +
  geom_polygon(
    data      = polygons,
    mapping   = aes(x = x, y = y, group = department, fill = department),
    color     = PAGE_BG,
    linewidth = 0.8
  ) +
  geom_text(
    data     = filter(budget, inside),
    mapping  = aes(x = lab_x, y = lab_y, label = label),
    color    = "#FAF8F1",
    size     = 5,
    fontface = "bold"
  ) +
  geom_text(
    data     = filter(budget, !inside),
    mapping  = aes(x = lab_x, y = lab_y, label = label),
    color    = INK,
    size     = 5,
    fontface = "bold"
  ) +
  coord_fixed(xlim = c(-1.25, 1.25), ylim = c(-1.25, 1.25), expand = FALSE) +
  scale_fill_manual(values = palette_named) +
  labs(
    title = "pie-basic · r · ggplot2 · anyplot.ai",
    fill  = "Department"
  ) +
  theme_void() +
  theme(
    plot.background     = element_rect(fill = PAGE_BG, color = PAGE_BG),
    plot.title          = element_text(
      color  = INK,
      size   = 12,
      hjust  = 0.5,
      face   = "bold",
      margin = margin(b = 10, t = 10)
    ),
    plot.title.position = "plot",
    legend.position     = "bottom",
    legend.text         = element_text(color = INK_SOFT, size = 10),
    legend.title        = element_text(color = INK, size = 11),
    legend.background   = element_rect(fill = ELEVATED_BG, color = INK_SOFT, linewidth = 0.5),
    legend.key.size     = unit(0.6, "cm"),
    legend.margin       = margin(6, 8, 6, 8),
    plot.margin         = margin(10, 20, 20, 20)
  )

ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)
