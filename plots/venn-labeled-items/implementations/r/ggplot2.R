#' anyplot.ai
#' venn-labeled-items: Chartgeist-Style Venn Diagram with Labeled Items
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-06-25

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint palette — circles use the first 3 positions
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
ITEM     <- "item"             # role: item
CIRCLE_A <- "Buzzworthy"       # role: circle_a
CIRCLE_B <- "Actually Useful"  # role: circle_b
CIRCLE_C <- "Everyone Uses It" # role: circle_c

# Data: replace this block with your own table, for example df <- read.csv("items.csv", check.names = FALSE)
set.seed(42)
membership <- c(
  "Metaverse"     = "A",   "Web3"        = "A",   "AI Pin"      = "A",  "Crypto Wallet" = "A",
  "Markdown"      = "B",   "Obsidian"    = "B",   "1Password"   = "B",
  "YouTube"       = "C",   "Chrome"      = "C",   "WhatsApp"    = "C",
  "GPT-4"         = "AB",  "Copilot"     = "AB",
  "TikTok"        = "AC",  "Threads"     = "AC",
  "Spotify"       = "BC",  "Notion"      = "BC",  "Google Maps" = "BC",
  "ChatGPT"       = "ABC", "iPhone"      = "ABC"
)
df <- tibble::tibble(
  !!ITEM     := names(membership),
  !!CIRCLE_A := grepl("A", membership),
  !!CIRCLE_B := grepl("B", membership),
  !!CIRCLE_C := grepl("C", membership)
)

# Plot: reads only df and the constants above
circle_cols <- c(CIRCLE_A, CIRCLE_B, CIRCLE_C)

# Circle geometry: symmetric equilateral triangle layout
r <- 2.5
d <- 2.5
cx <- c(0, -d / 2, d / 2)
cy <- c(d / sqrt(3), -d / (2 * sqrt(3)), -d / (2 * sqrt(3)))

theta <- seq(0, 2 * pi, length.out = 361)
circles <- bind_rows(lapply(1:3, function(i) {
  data.frame(circle = circle_cols[i], x = cx[i] + r * cos(theta), y = cy[i] + r * sin(theta))
}))
circles$circle <- factor(circles$circle, levels = circle_cols)

# Zone of each item, read from its three membership flags
zone_of <- function(in_a, in_b, in_c) paste0(c("A", "")[2 - in_a], c("B", "")[2 - in_b], c("C", "")[2 - in_c])
items <- df |>
  mutate(zone = zone_of(.data[[CIRCLE_A]], .data[[CIRCLE_B]], .data[[CIRCLE_C]]))

# Zone anchor centers (hand-tuned for the r = 2.5, d = 2.5 equilateral layout)
zone_anchors <- data.frame(
  zone = c("A",   "B",    "C",    "AB",   "AC",   "BC",   "ABC"),
  ax   = c(0.00, -2.30,   2.30,  -1.60,   1.60,   0.00,   0.00),
  ay   = c(2.90, -1.70,  -1.70,   0.95,   0.95,  -1.75,   0.05)
)

# Spread items vertically within each zone
items <- items |>
  left_join(zone_anchors, by = "zone") |>
  group_by(zone) |>
  mutate(
    ly = ay + (row_number() - (n() + 1) / 2) * 0.52
  ) |>
  ungroup()

plot_title <- "Tech Trends 2025 · venn-labeled-items · r · ggplot2 · anyplot.ai"

p <- ggplot() +
  # Semi-transparent circle fills (drawn back-to-front so overlaps blend)
  geom_polygon(data = circles, aes(x, y, fill = circle, group = circle), alpha = 0.13, color = NA) +
  # Circle outlines
  geom_path(data = circles, aes(x, y, color = circle, group = circle), linewidth = 1.1) +
  scale_fill_manual(values = IMPRINT_PALETTE) +
  scale_color_manual(values = IMPRINT_PALETTE) +
  # Item labels inside zones
  geom_text(
    data     = items,
    aes(x = ax, y = ly, label = .data[[ITEM]]),
    color    = INK,
    size     = 3.2,
    fontface = "plain"
  ) +
  # Category names outside each circle, on its outer side
  annotate("text", x = cx[1], y = cy[1] + r + 0.65,
           label = CIRCLE_A, color = IMPRINT_PALETTE[1],
           size = 4.0, fontface = "bold", hjust = 0.5, family = "serif") +
  annotate("text", x = cx[2] - 0.4, y = cy[2] - r - 0.60,
           label = CIRCLE_B, color = IMPRINT_PALETTE[2],
           size = 4.0, fontface = "bold", hjust = 1.0, family = "serif") +
  annotate("text", x = cx[3] + 0.4, y = cy[3] - r - 0.60,
           label = CIRCLE_C, color = IMPRINT_PALETTE[3],
           size = 4.0, fontface = "bold", hjust = 0.0, family = "serif") +
  coord_fixed(
    xlim = c(-5.5, 5.5),
    ylim = c(-6.5, 5.5)
  ) +
  labs(title = plot_title) +
  theme_void() +
  theme(
    legend.position  = "none",
    plot.background  = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background = element_rect(fill = PAGE_BG, color = NA),
    plot.title       = element_text(
      color  = INK,
      size   = 12,
      hjust  = 0.5,
      margin = margin(t = 8, b = 4)
    ),
    plot.margin = margin(15, 15, 15, 15)
  )

# Save — square canvas: 6 x 6 in * 400 dpi = 2400 x 2400 px
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)
