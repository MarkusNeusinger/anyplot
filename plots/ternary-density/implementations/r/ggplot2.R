#' anyplot.ai
#' ternary-density: Ternary Density Plot
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-07

library(ggplot2)
library(MASS)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint sequential ramp for filled cells (fields), per theme
SEQ_FIELDS <- if (THEME == "light") {
  list(colours = c("#66E2B2", "#009E73", "#024582", "#351E45"), values = c(0, 0.369, 0.803, 1))
} else {
  list(colours = c("#404C02", "#009E73", "#CDD9FF"), values = c(0, 0.487, 1))
}
# Contours must stand out from the ramp's high end: page color on the filled surface
CONTOUR_COLOR <- if (THEME == "light") "#FAF8F1" else "#1A1A17"

# Columns: set these to your table's column names
SAND <- "Sand (%)"  # role: component_a
SILT <- "Silt (%)"  # role: component_b
CLAY <- "Clay (%)"  # role: component_c

# Data: sediment composition (sand / silt / clay) of three geological facies
# replace this block with your own table, for example df <- read.csv("sediment.csv", check.names = FALSE)
set.seed(42)
n <- 600
sand1  <- rbeta(n, 8, 2)
split1 <- runif(n, 0.25, 0.75)
silt2  <- rbeta(n, 8, 2)
split2 <- runif(n, 0.25, 0.75)
clay3  <- rbeta(n, 8, 2)
split3 <- runif(n, 0.25, 0.75)
sand <- c(sand1, (1 - silt2) * split2, (1 - clay3) * split3)
silt <- c((1 - sand1) * split1, silt2, (1 - clay3) * (1 - split3))
clay <- c((1 - sand1) * (1 - split1), (1 - silt2) * (1 - split2), clay3)
df <- tibble::tibble(
  !!SAND := 100 * sand,
  !!SILT := 100 * silt,
  !!CLAY := 100 * clay
)

# Plot
# Ternary -> Cartesian: Sand = top (0.5, TRI_H), Silt = bottom-left (0, 0), Clay = bottom-right (1, 0)
TRI_H  <- sqrt(3) / 2
df     <- df[stats::complete.cases(df[c(SAND, SILT, CLAY)]), ]
total  <- df[[SAND]] + df[[SILT]] + df[[CLAY]]
cart_x <- 0.5 * df[[SAND]] / total + df[[CLAY]] / total
cart_y <- TRI_H * df[[SAND]] / total

# KDE on Cartesian coordinates; the triangle lies in [0, 1] x [0, TRI_H]
kde          <- kde2d(cart_x, cart_y, n = 300, lims = c(0, 1, 0, TRI_H))
density_df   <- expand.grid(x = kde$x, y = kde$y)
density_df$z <- as.vector(kde$z)

# Mask density values outside the triangle
inside <- with(density_df, y >= 0 & x >= y / sqrt(3) & x <= 1 - y / sqrt(3))
density_df$z[!inside] <- NA

# Ternary grid at 20 / 40 / 60 / 80 %: three families of parallels, ending on the edges
levels <- c(0.2, 0.4, 0.6, 0.8)
grid_segs <- do.call(rbind, lapply(levels, function(f) {
  rbind(
    data.frame(x = f * 0.5,       xend = 1 - f * 0.5,  y = f * TRI_H, yend = f * TRI_H),  # constant sand
    data.frame(x = f,             xend = 0.5 + 0.5 * f, y = 0,        yend = (1 - f) * TRI_H),  # constant clay
    data.frame(x = 1 - f,         xend = 0.5 * (1 - f), y = 0,        yend = (1 - f) * TRI_H)   # constant silt
  )
}))

# Edge tick labels: sand on the right edge, clay on the bottom, silt on the left edge
pct <- function(f) sprintf("%d", round(f * 100))
edge_labels <- rbind(
  data.frame(x = 1 - 0.5 * levels + 0.045, y = levels * TRI_H + 0.025, label = pct(levels), hj = 0),
  data.frame(x = levels,                   y = -0.04,                  label = pct(levels), hj = 0.5),
  data.frame(x = 0.5 * (1 - levels) - 0.045, y = (1 - levels) * TRI_H + 0.025, label = pct(levels), hj = 1)
)

tri_border <- data.frame(x = c(0.5, 0, 1, 0.5), y = c(TRI_H, 0, 0, TRI_H))

p <- ggplot() +
  geom_raster(data = density_df, aes(x = x, y = y, fill = z), interpolate = TRUE) +
  geom_contour(
    data = density_df, aes(x = x, y = y, z = z),
    color = CONTOUR_COLOR, alpha = 0.7, linewidth = 0.25, na.rm = TRUE
  ) +
  # Grid: a wider half-transparent page-color halo under a thin soft-ink line,
  # so every line stays traceable through the density peaks in both themes
  geom_segment(
    data = grid_segs, aes(x = x, xend = xend, y = y, yend = yend),
    color = PAGE_BG, alpha = 0.5, linewidth = 0.45
  ) +
  geom_segment(
    data = grid_segs, aes(x = x, xend = xend, y = y, yend = yend),
    color = INK_SOFT, alpha = 0.8, linewidth = 0.2
  ) +
  geom_path(data = tri_border, aes(x = x, y = y), color = INK, linewidth = 0.6) +
  geom_text(
    data = edge_labels, aes(x = x, y = y, label = label, hjust = hj),
    color = INK_SOFT, size = 3.6
  ) +
  annotate("text", x = 0.5,   y = TRI_H + 0.07, label = SAND,
           color = INK, size = 5, fontface = "bold") +
  annotate("text", x = 0.02, y = -0.10, label = SILT,
           color = INK, size = 5, fontface = "bold", hjust = 0.5) +
  annotate("text", x = 0.98,  y = -0.10, label = CLAY,
           color = INK, size = 5, fontface = "bold", hjust = 0.5) +
  scale_fill_gradientn(
    colours  = SEQ_FIELDS$colours,
    values   = SEQ_FIELDS$values,
    name     = "Density",
    na.value = "transparent"
  ) +
  coord_fixed(xlim = c(-0.12, 1.12), ylim = c(-0.15, TRI_H + 0.12), expand = FALSE) +
  labs(
    title    = "ternary-density · r · ggplot2 · anyplot.ai",
    subtitle = "Sand / silt / clay composition of three sediment facies"
  ) +
  theme_void(base_size = 10) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    plot.title        = element_text(color = INK, size = 14, hjust = 0.5,
                                     margin = margin(t = 6, b = 3)),
    plot.subtitle     = element_text(color = INK_SOFT, size = 10, hjust = 0.5,
                                     margin = margin(b = 4)),
    legend.title      = element_text(color = INK, size = 11),
    legend.title.position = "top",
    legend.text       = element_text(color = INK_SOFT, size = 9),
    legend.background = element_rect(fill = ELEVATED_BG, color = NA, linewidth = 0),
    legend.key.width  = unit(0.18, "in"),
    legend.key.height = unit(0.36, "in"),
    legend.position   = "right",
    plot.margin       = margin(4, 6, 6, 6)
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
