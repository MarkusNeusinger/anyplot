#' anyplot.ai
#' swarm-basic: Basic Swarm Plot
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-07-26

library(ggplot2)
library(dplyr)
library(ragg)
library(scales)

# --- Theme tokens ------------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
CONDITION <- "Experimental Condition"  # role: category
REACTION  <- "Reaction Time (ms)"      # role: value

# Data: replace this block with your own table, for example df <- read.csv("reaction.csv", check.names = FALSE)
# Reaction times across a cognitive-load experiment (psychology research)
set.seed(42)
conditions <- c("Baseline", "Low Load", "High Load", "Time Pressure")
means <- c(420, 460, 540, 580)
sds   <- c(45, 50, 65, 70)
n_per_condition <- 45
df <- bind_rows(lapply(seq_along(conditions), function(i) {
  tibble::tibble(
    !!CONDITION := conditions[i],
    !!REACTION  := rnorm(n_per_condition, mean = means[i], sd = sds[i])
  )
}))

# Plot: reads only df and the constants above
# Swarm layout: bin observations along the value axis, then rank within each bin
# so points close in value spread symmetrically around the category's center
# line (ggplot2 has no native beeswarm geom).
df <- df |> mutate(!!CONDITION := factor(.data[[CONDITION]], levels = unique(.data[[CONDITION]])))
categories    <- levels(df[[CONDITION]])
bin_width     <- diff(range(df[[REACTION]], na.rm = TRUE)) / 24
point_spacing <- 0.05
max_offset    <- 0.42

df <- df |>
  mutate(value_bin = round(.data[[REACTION]] / bin_width)) |>
  group_by(.data[[CONDITION]], value_bin) |>
  mutate(
    bin_rank = rank(.data[[REACTION]], ties.method = "first"),
    bin_n    = n(),
    x_offset = pmin(pmax((bin_rank - (bin_n + 1) / 2) * point_spacing, -max_offset), max_offset)
  ) |>
  ungroup() |>
  mutate(swarm_x = as.numeric(.data[[CONDITION]]) + x_offset)

category_means <- df |>
  group_by(.data[[CONDITION]]) |>
  summarise(mean_value = mean(.data[[REACTION]], na.rm = TRUE), x_pos = as.numeric(.data[[CONDITION]][1]), .groups = "drop")

p <- ggplot(df, aes(x = swarm_x, y = .data[[REACTION]])) +
  geom_point(
    aes(fill = .data[[CONDITION]]), shape = 21, size = 3.1, stroke = 0.3,
    color = PAGE_BG, alpha = 0.85
  ) +
  geom_point(
    data = category_means,
    aes(x = x_pos, y = mean_value),
    shape = 18, size = 3.4, color = INK, alpha = 0.9
  ) +
  scale_fill_manual(values = rep_len(IMPRINT_PALETTE, length(categories)), guide = "none") +
  scale_x_continuous(
    breaks = seq_along(categories),
    labels = categories,
    expand = expansion(mult = c(0.1, 0.1))
  ) +
  labs(
    title = "swarm-basic · r · ggplot2 · anyplot.ai",
    x = CONDITION,
    y = REACTION
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background     = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background    = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.x  = element_blank(),
    panel.grid.minor    = element_blank(),
    panel.grid.major.y  = element_line(color = scales::alpha(INK, 0.15), linewidth = 0.3),
    axis.title          = element_text(color = INK, size = 10),
    axis.text           = element_text(color = INK_SOFT, size = 8),
    axis.ticks          = element_blank(),
    axis.line           = element_line(color = INK_SOFT, linewidth = 0.3),
    plot.title          = element_text(color = INK, size = 12)
  )

# --- Save --------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)
