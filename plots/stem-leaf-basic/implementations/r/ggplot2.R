#' anyplot.ai
#' stem-leaf-basic: Stem-and-Leaf Plot for Small Numeric Samples
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 87/100 | Created: 2026-12-23

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens
THEME    <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG  <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK      <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
SIDES <- 2  # the back-to-back form has exactly two sides; other group counts get one panel each

# Columns: set these to your table's column names
BUILD_TIME <- "Build time (min)"  # role: value
CACHE      <- "Build cache"       # role: group

# Data: replace this block with your own table, for example df <- read.csv("builds.csv", check.names = FALSE)
set.seed(42)
warm <- round(rnorm(26, mean = 31, sd = 7))
cold <- round(c(rnorm(22, mean = 64, sd = 9), 97, 104))
df <- tibble::tibble(
  !!CACHE      := rep(c("Warm cache", "Cold cache"), times = c(length(warm), length(cold))),
  !!BUILD_TIME := c(warm, cold)
)

# Plot: reads only df and the constants above
df <- df |>
  filter(!is.na(.data[[BUILD_TIME]]), !is.na(.data[[CACHE]])) |>
  mutate(!!CACHE := factor(.data[[CACHE]], levels = unique(.data[[CACHE]])))
groups <- levels(df[[CACHE]])
back_to_back <- length(groups) == SIDES

# Leaf unit: a power of ten that gives two-digit-range stems for the data's span
span <- diff(range(df[[BUILD_TIME]]))
leaf_unit <- 10^(floor(log10(max(span, 1e-9))) - 1)

leaves <- df |>
  mutate(
    scaled = round(.data[[BUILD_TIME]] / leaf_unit),
    stem   = scaled %/% 10,
    leaf   = scaled %% 10,
    side   = if (back_to_back) ifelse(as.integer(.data[[CACHE]]) == 1, -1, 1) else 1
  ) |>
  arrange(.data[[CACHE]], stem, leaf) |>
  group_by(.data[[CACHE]], stem) |>
  mutate(x = side * (1 + row_number())) |>
  ungroup()

stems <- tibble::tibble(stem = seq(min(leaves$stem), max(leaves$stem)))
top_stem <- min(stems$stem)
reach <- max(abs(leaves$x), 12) + 0.6
stem_half <- 0.35 * max(nchar(stems$stem)) + 0.45

key_value <- leaves$scaled[which.min(abs(leaves$scaled - median(leaves$scaled)))]
fmt <- function(v) format(v, scientific = FALSE, trim = TRUE, drop0trailing = TRUE, big.mark = ",")
key_text <- sprintf("Key: %s | %s = %s  ·  %s",
                    key_value %/% 10, key_value %% 10, fmt(key_value * leaf_unit), BUILD_TIME)

divider <- tibble::tibble(x = if (back_to_back) c(-stem_half, stem_half) else stem_half)

title <- "CI Build Times · stem-leaf-basic · r · ggplot2 · anyplot.ai"
title_size <- round(12 * min(1, 67 / nchar(title)))

p <- ggplot() +
  geom_segment(
    data = divider,
    aes(x = x, xend = x, y = top_stem - 0.6, yend = max(stems$stem) + 0.5),
    color = INK_SOFT, linewidth = 0.6
  ) +
  geom_text(
    data = stems, aes(x = 0, y = stem, label = stem),
    family = "mono", fontface = "bold", size = 5.2, color = INK
  ) +
  geom_text(
    data = leaves,
    aes(x = x, y = stem, label = leaf, color = .data[[CACHE]]),
    family = "mono", fontface = "bold", size = 5.2
  ) +
  scale_color_manual(values = IMPRINT_PALETTE, guide = "none") +
  scale_y_reverse(expand = expansion(add = c(0.5, 0.3))) +
  scale_x_continuous(limits = c(if (back_to_back) -reach else -stem_half - 0.6, reach), expand = c(0, 0)) +
  labs(title = title, caption = key_text) +
  theme_void(base_size = 8) +
  theme(
    plot.background  = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background = element_rect(fill = PAGE_BG, color = NA),
    plot.title       = element_text(color = INK, size = title_size, face = "bold",
                                    hjust = 0.5, margin = margin(b = 10)),
    plot.caption     = element_text(color = INK_SOFT, size = 9, family = "mono",
                                    hjust = 0.5, margin = margin(t = 10)),
    strip.text       = element_text(color = INK, size = 10, face = "bold", margin = margin(b = 6)),
    plot.margin      = margin(16, 24, 14, 24)
  )

if (back_to_back) {
  group_labels <- tibble::tibble(
    x = c(-(stem_half + 0.6), stem_half + 0.6),
    label = groups,
    hjust = c(1, 0)
  )
  p <- p +
    geom_text(
      data = group_labels,
      aes(x = x, y = top_stem - 1, label = label, hjust = hjust),
      color = INK, fontface = "bold", size = 3.6
    ) +
    annotate("text", x = 0, y = top_stem - 1, label = "Stem",
             color = INK_SOFT, size = 3.0, fontface = "italic")
} else {
  p <- p + facet_wrap(vars(.data[[CACHE]]), nrow = 1)
}

# Save
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)
