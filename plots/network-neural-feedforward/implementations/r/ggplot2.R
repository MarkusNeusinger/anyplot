#' anyplot.ai
#' network-neural-feedforward: Neural Network Architecture Diagram with Fully Connected Layers
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 88/100 | Created: 2026-12-23

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"

# Imprint palette: one hue per layer type, in the order the types first appear
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
MAX_DRAWN <- 10  # a layer wider than this shows half above and half below an ellipsis

# Columns: set these to your table's column names
LAYER_ORDER <- "Layer order"  # role: layer_order
LAYER_NAME  <- "Layer"        # role: layer_name
LAYER_TYPE  <- "Layer type"   # role: layer_type
UNITS       <- "Units"        # role: units
ACTIVATION  <- "Activation"   # role: activation

# Data: replace this block with your own table, for example df <- read.csv("layers.csv", check.names = FALSE)
# A model that routes each incoming city service request to one of six departments
df <- tibble::tibble(
  !!LAYER_ORDER := 1:5,
  !!LAYER_NAME  := c("Request features", "Hidden 1", "Hidden 2", "Hidden 3", "Department"),
  !!LAYER_TYPE  := c("input", "hidden", "hidden", "hidden", "output"),
  !!UNITS       := c(32L, 64L, 32L, 16L, 6L),
  !!ACTIVATION  := c(NA, "ReLU", "ReLU", "ReLU", "softmax")
)

# Plot: reads only df and the constants above
layers <- df |>
  arrange(.data[[LAYER_ORDER]]) |>
  mutate(
    x         = row_number(),
    type      = factor(.data[[LAYER_TYPE]], levels = unique(.data[[LAYER_TYPE]])),
    n_true    = .data[[UNITS]],
    truncated = !is.na(n_true) & n_true > MAX_DRAWN,
    n_drawn   = ifelse(is.na(n_true), 0L, pmin(n_true, MAX_DRAWN)),
    n_slots   = n_drawn + truncated,
    label_top = .data[[LAYER_NAME]],
    label_bot = paste0(
      ifelse(is.na(n_true), "units unknown", paste(format(n_true, big.mark = ","), "units")),
      ifelse(is.na(.data[[ACTIVATION]]) | .data[[ACTIVATION]] == "", "", paste0("\n", .data[[ACTIVATION]]))
    )
  )

# One row per drawn circle; a truncated layer leaves its middle slot to the ellipsis
nodes <- layers |>
  filter(n_drawn > 0) |>
  rowwise() |>
  reframe(
    x = x, type = type,
    slot = if (truncated) setdiff(seq_len(n_slots), ceiling(n_drawn / 2) + 1) else seq_len(n_slots),
    y = (n_slots + 1) / 2 - slot
  )

ellipsis <- layers |>
  filter(truncated) |>
  mutate(y = (n_slots + 1) / 2 - (ceiling(n_drawn / 2) + 1)) |>
  select(x, y) |>
  cross_join(tibble::tibble(dy = c(-0.22, 0, 0.22))) |>
  mutate(y = y + dy)

# Every drawn circle joins every drawn circle of the next layer, and nothing else
links <- inner_join(
  nodes |> select(x, y),
  nodes |> select(x_next = x, y_next = y) |> mutate(x = x_next - 1),
  by = "x", relationship = "many-to-many"
)

n_weights <- sum(head(layers$n_true, -1) * tail(layers$n_true, -1), na.rm = TRUE)
half_span <- max(layers$n_slots, 1) / 2
type_colors <- setNames(IMPRINT_PALETTE[seq_along(levels(layers$type))], levels(layers$type))

plot_title <- "Service Request Router · network-neural-feedforward · r · ggplot2 · anyplot.ai"
title_size <- max(8, round(12 * min(1, 67 / nchar(plot_title))))

p <- ggplot() +
  geom_segment(
    data = links,
    aes(x = x, y = y, xend = x_next, yend = y_next),
    color = INK_MUTED, alpha = 0.35, linewidth = 0.25
  ) +
  geom_point(
    data = nodes,
    aes(x = x, y = y, fill = type),
    shape = 21, size = 6.2, stroke = 0.9, color = PAGE_BG
  ) +
  geom_point(data = ellipsis, aes(x = x, y = y), color = INK_SOFT, size = 1.1) +
  geom_text(
    data = layers, aes(x = x, y = half_span + 0.55, label = label_top),
    color = INK, size = 3.7, fontface = "bold", vjust = 0
  ) +
  geom_text(
    data = layers, aes(x = x, y = -half_span - 0.45, label = label_bot),
    color = INK_SOFT, size = 3.1, vjust = 1, lineheight = 0.95
  ) +
  scale_fill_manual(values = type_colors, name = LAYER_TYPE) +
  scale_x_continuous(expand = expansion(add = 0.45)) +
  scale_y_continuous(expand = expansion(add = c(1.35, 0.95))) +
  labs(
    title = plot_title,
    subtitle = sprintf(
      "Fully connected feed-forward network · %d layers · %s weights without biases",
      nrow(layers), format(n_weights, big.mark = ",")
    )
  ) +
  guides(fill = guide_legend(override.aes = list(size = 5))) +
  theme_void(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    plot.title        = element_text(color = INK, size = title_size, face = "bold", hjust = 0.5),
    plot.subtitle     = element_text(color = INK_SOFT, size = 9, hjust = 0.5, margin = margin(t = 4, b = 2)),
    legend.position   = "bottom",
    legend.background = element_rect(fill = PAGE_BG, color = NA),
    legend.title      = element_text(color = INK, size = 10),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    plot.margin       = margin(14, 18, 10, 18)
  )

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
