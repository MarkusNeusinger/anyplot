#' anyplot.ai
#' arc-basic: Basic Arc Diagram
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-02

library(ggplot2)
library(dplyr)
library(tibble)
library(tidyr)
library(ragg)

# Theme tokens (Imprint palette)
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
SOURCE <- "source"        # role: source
TARGET <- "target"        # role: target

# Data: replace this block with your own table, for example df <- read.csv("edges.csv", check.names = FALSE)
# Hamlet characters; one row per connection
set.seed(42)
df <- tibble::tibble(
  !!SOURCE := c("Hamlet", "Hamlet", "Hamlet", "Hamlet", "Hamlet", "Hamlet",
                "Hamlet", "Hamlet", "Hamlet", "Claudius", "Claudius",
                "Claudius", "Claudius", "Ophelia", "Ophelia", "Polonius",
                "Horatio"),
  !!TARGET := c("Horatio", "Claudius", "Gertrude", "Ophelia", "Polonius",
                "Laertes", "Marcellus", "Rosencrantz", "Guildenstern",
                "Gertrude", "Polonius", "Rosencrantz", "Guildenstern",
                "Polonius", "Laertes", "Laertes", "Marcellus"),
  Relationship = c("Friendship", "Political", "Family", "Romantic", "Political",
                "Political", "Friendship", "Friendship", "Friendship",
                "Romantic", "Political", "Political", "Political", "Family",
                "Family", "Family", "Friendship")
)

# Plot: reads only df and the constants above
df <- df %>%
  filter(!is.na(.data[[SOURCE]]), !is.na(.data[[TARGET]])) %>%
  mutate(edge_id = row_number())

# Nodes sit on the line in the order they first appear in the data
node_names <- unique(as.vector(rbind(df[[SOURCE]], df[[TARGET]])))
node_df <- tibble(name = node_names, x = seq_along(node_names))

edges_df <- df %>%
  mutate(x1 = match(.data[[SOURCE]], node_names),
         x2 = match(.data[[TARGET]], node_names))

# Semi-ellipse arcs: height proportional to span distance
arc_data <- edges_df %>%
  rowwise() %>%
  mutate(pts = list({
    cx <- (x1 + x2) / 2
    r  <- abs(x2 - x1) / 2
    t  <- seq(pi, 0, length.out = 80)
    tibble(arc_x = cx + r * cos(t), arc_y = 0.55 * r * sin(t))
  })) %>%
  ungroup() %>%
  unnest(cols = c(pts))

arc_top <- max(arc_data$arc_y)

# Title: 36 chars < 67 baseline, so full default size
plot_title <- "arc-basic · r · ggplot2 · anyplot.ai"
n_chars    <- nchar(plot_title)
title_size <- max(8L, round(12 * min(1.0, 67 / n_chars)))

# Relationship colors: Imprint palette positions in alphabetical order (Family first)
TYPE       <- setdiff(names(df), c(SOURCE, TARGET, "edge_id"))[1]  # optional edge-type column
rel_types  <- sort(unique(df[[TYPE]][!is.na(df[[TYPE]])]))
rel_colors <- setNames(IMPRINT_PALETTE[seq_along(rel_types)], rel_types)

p <- ggplot() +
  # Arcs above the baseline
  geom_path(
    data = arc_data,
    aes(x = arc_x, y = arc_y, group = edge_id, color = .data[[TYPE]]),
    linewidth = 0.85, alpha = 0.60
  ) +
  # Horizontal baseline
  geom_hline(yintercept = 0, color = INK_SOFT, linewidth = 0.35) +
  # Nodes as filled circles on the baseline
  geom_point(
    data = node_df, aes(x = x, y = 0),
    shape = 21, size = 3.0, fill = INK, color = PAGE_BG, stroke = 0.8
  ) +
  # Node labels rotated below baseline
  geom_text(
    data = node_df, aes(x = x, y = -0.06 * arc_top, label = name),
    color = INK_SOFT, size = 3.5, angle = 40, hjust = 1, vjust = 1
  ) +
  scale_color_manual(values = rel_colors, name = TYPE) +
  scale_x_continuous(expand = expansion(mult = c(0.08, 0.08))) +
  coord_cartesian(ylim = c(-0.32 * arc_top, 1.13 * arc_top), clip = "off") +
  labs(title = plot_title) +
  theme_void() +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    plot.title        = element_text(color = INK, size = title_size,
                                      hjust = 0.5, face = "bold",
                                      margin = margin(t = 10, b = 6)),
    legend.position   = "bottom",
    legend.direction  = "horizontal",
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.title      = element_text(color = INK, size = 9, face = "bold"),
    legend.background = element_rect(fill = ELEVATED_BG, color = NA),
    legend.key        = element_rect(fill = NA, color = NA),
    legend.margin     = margin(2, 8, 4, 8),
    plot.margin       = margin(20, 20, 20, 20)
  )

ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)
