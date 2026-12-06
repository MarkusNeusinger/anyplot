#' anyplot.ai
#' ternary-density: Ternary Density Plot
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-05-19

library(ggplot2)
library(MASS)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint continuous ramp (fields: coloured cells fill the plot), low -> high
SEQ_FIELDS <- if (THEME == "light") {
  list(colours = c("#66E2B2", "#009E73", "#024582", "#351E45"), values = c(0, 0.369, 0.803, 1))
} else {
  list(colours = c("#404C02", "#009E73", "#CDD9FF"), values = c(0, 0.487, 1))
}

# Columns: set these to your table's column names
SAND <- "Sand (%)"  # role: component_a
SILT <- "Silt (%)"  # role: component_b
CLAY <- "Clay (%)"  # role: component_c

# Data: replace this block with your own table, for example df <- read.csv("sediments.csv", check.names = FALSE)
# Sediment composition (sand / silt / clay) of three geological facies, each concentrated near one vertex
set.seed(42)
n <- 600
sandy  <- rbeta(n, 8, 2)
silty  <- rbeta(n, 8, 2)
clayey <- rbeta(n, 8, 2)
split  <- runif(3 * n, 0.25, 0.75)
main   <- c(sandy, silty, clayey)
rest   <- (1 - main) * split
other  <- (1 - main) * (1 - split)
facies <- rep(1:3, each = n)
df <- tibble::tibble(
  !!SAND := ifelse(facies == 1, main, rest),
  !!SILT := ifelse(facies == 1, rest, ifelse(facies == 2, main, other)),
  !!CLAY := ifelse(facies == 1, other, ifelse(facies == 2, other, main))
)

# Plot: reads only df and the constants above
TRI_H <- sqrt(3) / 2  # height of the equilateral triangle with side 1

# Ternary -> Cartesian: Sand = top, Silt = bottom-left, Clay = bottom-right
total  <- df[[SAND]] + df[[SILT]] + df[[CLAY]]
cart_x <- 0.5 * df[[SAND]] / total + df[[CLAY]] / total
cart_y <- TRI_H * df[[SAND]] / total

# KDE on the Cartesian coordinates, masked to the triangle
has_xy <- is.finite(cart_x) & is.finite(cart_y)
kde <- kde2d(cart_x[has_xy], cart_y[has_xy], n = 300, lims = c(0, 1, 0, TRI_H))
density_df   <- expand.grid(x = kde$x, y = kde$y)
density_df$z <- as.vector(kde$z)
inside <- with(density_df, y >= 0 & x >= y / sqrt(3) & x <= 1 - y / sqrt(3))
density_df$z[!inside] <- NA

# Ternary reference grid at 20 / 40 / 60 / 80 % (three families of parallels)
grid_segs <- do.call(rbind, lapply(c(0.2, 0.4, 0.6, 0.8), function(f) {
  yv <- f * TRI_H
  rbind(
    data.frame(x = yv / sqrt(3), xend = 1 - yv / sqrt(3),  y = yv, yend = yv),
    data.frame(x = f,            xend = 0.5 * (1 - f) + f, y = 0,  yend = (1 - f) * TRI_H),
    data.frame(x = 1 - f,        xend = 0.5 * (1 - f),     y = 0,  yend = (1 - f) * TRI_H)
  )
}))

tri_border <- data.frame(x = c(0.5, 0, 1, 0.5), y = c(TRI_H, 0, 0, TRI_H))

p <- ggplot() +
  geom_raster(data = density_df, aes(x = x, y = y, fill = z), interpolate = TRUE) +
  geom_contour(data = density_df, aes(x = x, y = y, z = z),
               color = PAGE_BG, alpha = 0.6, linewidth = 0.25, na.rm = TRUE) +
  geom_segment(data = grid_segs, aes(x = x, xend = xend, y = y, yend = yend),
               color = INK_SOFT, alpha = 0.35, linewidth = 0.2) +
  geom_path(data = tri_border, aes(x = x, y = y), color = INK, linewidth = 0.6) +
  annotate("text", x = 0.5,   y = TRI_H + 0.07, label = sub(" .*", "", SAND),
           color = INK, size = 4.2, fontface = "bold") +
  annotate("text", x = -0.02, y = -0.07, label = sub(" .*", "", SILT),
           color = INK, size = 4.2, fontface = "bold", hjust = 0.5) +
  annotate("text", x = 1.02,  y = -0.07, label = sub(" .*", "", CLAY),
           color = INK, size = 4.2, fontface = "bold", hjust = 0.5) +
  scale_fill_gradientn(
    colours  = SEQ_FIELDS$colours,
    values   = SEQ_FIELDS$values,
    name     = "Density",
    na.value = "transparent",
    guide    = guide_colorbar(barwidth = 0.9, barheight = 9,
                              title.position = "top", title.hjust = 0.5)
  ) +
  coord_fixed(xlim = c(-0.1, 1.1), ylim = c(-0.12, TRI_H + 0.1), expand = FALSE) +
  labs(
    title    = "ternary-density · r · ggplot2 · anyplot.ai",
    subtitle = "Sediment composition across three geological facies"
  ) +
  theme_void(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    plot.title        = element_text(color = INK, size = 12, hjust = 0.5,
                                     margin = margin(t = 4, b = 3)),
    plot.subtitle     = element_text(color = INK_SOFT, size = 9, hjust = 0.5,
                                     margin = margin(b = 4)),
    legend.title      = element_text(color = INK, size = 10),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.background = element_rect(fill = ELEVATED_BG, color = NA, linewidth = 0),
    legend.position   = "right",
    plot.margin       = margin(6, 10, 8, 10)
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
