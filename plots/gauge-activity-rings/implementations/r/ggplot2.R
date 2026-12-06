#' anyplot.ai
#' gauge-activity-rings: Activity Rings Progress Chart
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-06-14

library(ggplot2)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"

# Imprint palette
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
METRIC <- "metric"  # role: metric
VALUE  <- "value"   # role: value
GOAL   <- "goal"    # role: goal

# Data: replace this block with your own table, for example df <- read.csv("activity.csv", check.names = FALSE)
df <- tibble::tibble(
  !!METRIC := c("Move (kcal)", "Exercise (min)", "Stand (hr)"),
  !!VALUE  := c(420, 25, 9),
  !!GOAL   := c(600, 30, 12)
)

# Plot
# Arc path helper: clockwise from the top (pi/2), fraction of a full turn
n_pts <- 360
arc_path <- function(r, frac) {
  a <- seq(pi / 2, pi / 2 - frac * 2 * pi, length.out = max(3, round(n_pts * frac) + 1))
  data.frame(x = r * cos(a), y = r * sin(a))
}

df <- df[!is.na(df[[VALUE]]) & !is.na(df[[GOAL]]), ]
n         <- nrow(df)
fraction  <- pmin(df[[VALUE]] / df[[GOAL]], 1.0)
radius    <- 2.8 - 0.8 * (seq_len(n) - 1)
ring_col  <- IMPRINT_PALETTE[seq_len(n)]
r_out     <- max(radius)

track_df <- do.call(rbind, lapply(seq_len(n), function(i) {
  d <- arc_path(radius[i], 1.0)
  d$group <- df[[METRIC]][i]
  d$color <- ring_col[i]
  d
}))
arc_df <- do.call(rbind, lapply(seq_len(n), function(i) {
  d <- arc_path(radius[i], fraction[i])
  d$group <- df[[METRIC]][i]
  d$color <- ring_col[i]
  d
}))

# Label block on the right: metric name in the ring color, details in soft ink
ly <- ((n - 1) / 2 - (seq_len(n) - 1)) * 1.9
name_df <- data.frame(lx = r_out + 0.55, ly = ly + 0.45, label = df[[METRIC]], color = ring_col)
detail_df <- data.frame(
  lx = r_out + 0.55, ly = ly - 0.3,
  label = paste0(df[[VALUE]], "/", df[[GOAL]], "\n", round(fraction * 100), "%")
)

# Center annotation: average completion
avg_pct <- round(mean(fraction) * 100)

p <- ggplot() +
  geom_path(
    data = track_df, aes(x = x, y = y, group = group, color = color),
    linewidth = 9, alpha = 0.15, lineend = "round"
  ) +
  geom_path(
    data = arc_df, aes(x = x, y = y, group = group, color = color),
    linewidth = 9, lineend = "round"
  ) +
  scale_color_identity() +
  geom_text(
    data = name_df, aes(x = lx, y = ly, label = label, color = color),
    hjust = 0, vjust = 0.5, size = 4.6, fontface = "bold"
  ) +
  geom_text(
    data = detail_df, aes(x = lx, y = ly, label = label),
    hjust = 0, vjust = 0.5, size = 4.2, lineheight = 1.35, color = INK_SOFT
  ) +
  annotate(
    "text", x = 0, y = 0.28, label = paste0(avg_pct, "%"),
    color = INK, size = 7.5, fontface = "bold", hjust = 0.5, vjust = 0.5
  ) +
  annotate(
    "text", x = 0, y = -0.42, label = "avg",
    color = INK_MUTED, size = 4.5, hjust = 0.5, vjust = 0.5
  ) +
  coord_fixed(xlim = c(-(r_out + 0.7), r_out + 2.8), ylim = c(-(r_out + 0.7), r_out + 0.7)) +
  labs(title = "gauge-activity-rings · r · ggplot2 · anyplot.ai") +
  theme_void() +
  theme(
    plot.background  = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background = element_rect(fill = PAGE_BG, color = NA),
    plot.title       = element_text(color = INK, size = 12, hjust = 0.5,
                                    margin = margin(t = 18, b = 10)),
    plot.margin      = margin(20, 20, 20, 20)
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
