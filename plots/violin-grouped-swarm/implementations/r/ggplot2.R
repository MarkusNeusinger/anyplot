#' anyplot.ai
#' violin-grouped-swarm: Grouped Violin Plot with Swarm Overlay
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-11-22

library(ggplot2)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
TASK      <- "Task type"           # role: category
EXPERTISE <- "Expertise level"     # role: group
RESPONSE  <- "Response time (ms)"  # role: value

# Data: replace this block with your own table, for example df <- read.csv("times.csv", check.names = FALSE)
set.seed(42)
n_per_group <- 50
cells <- expand.grid(
  group    = c("Junior", "Senior"),
  category = c("Data Entry", "Analysis", "Decision-Making"),
  stringsAsFactors = FALSE
)
cells$mean <- c(800, 520, 1500, 975, 2200, 1430)
cells$sd   <- c(200, 150, 300, 225, 350, 262.5)
df <- tibble::tibble(
  !!TASK      := rep(cells$category, each = n_per_group),
  !!EXPERTISE := rep(cells$group, each = n_per_group),
  !!RESPONSE  := pmax(100, rnorm(nrow(cells) * n_per_group,
                                 mean = rep(cells$mean, each = n_per_group),
                                 sd   = rep(cells$sd, each = n_per_group)))
)

# Plot: reads only df and the constants above
df[[TASK]]      <- factor(df[[TASK]], levels = unique(df[[TASK]]))
df[[EXPERTISE]] <- factor(df[[EXPERTISE]], levels = unique(df[[EXPERTISE]]))

# Swarm layout: sideways offsets within each category-group cell (layout only,
# values stay on the value axis). Points in the same value bin spread out evenly.
n_groups <- nlevels(df[[EXPERTISE]])
n_cats   <- nlevels(df[[TASK]])
dodge    <- 0.9
slot     <- dodge / n_groups
violin_w <- slot * 0.92   # full width of each violin at its widest point
y_range  <- diff(range(df[[RESPONSE]], na.rm = TRUE))

# Approximate pixel scale of the panel, so dots are kept apart in screen space
px_per_x <- 3200 * 0.88 / (n_cats - 1 + 1.2)
px_per_y <- 1800 * 0.70 / (y_range * 1.1)
dot_px   <- 20
dot_x    <- dot_px / px_per_x

swarm_x <- numeric(nrow(df))
cell_id <- interaction(df[[TASK]], df[[EXPERTISE]], drop = TRUE)
for (cell in levels(cell_id)) {
  rows <- which(cell_id == cell)
  vals <- df[[RESPONSE]][rows]
  # Violin half-width at each value, same density ggplot draws (scale = "width")
  dens <- stats::density(vals, n = 512, na.rm = TRUE,
                         from = min(vals, na.rm = TRUE), to = max(vals, na.rm = TRUE))
  half <- stats::approx(dens$x, dens$y / max(dens$y) * violin_w / 2, xout = vals)$y
  limit <- pmax(half - dot_x / 2, 0)
  cand_step <- dot_x / 2
  placed_x <- numeric(0)
  placed_y <- numeric(0)
  offset <- numeric(length(rows))
  for (i in order(vals)) {
    if (is.na(vals[i])) next
    k <-floor(limit[i] / cand_step)
    cands <- c(0, as.vector(rbind(seq_len(k), -seq_len(k)))) * cand_step
    best <- cands[1]
    best_gap <- -Inf
    for (cx in cands) {
      if (length(placed_x) == 0) { best <- cx; break }
      gap <- min(sqrt(((cx - placed_x) * px_per_x)^2 + ((vals[i] - placed_y) * px_per_y)^2))
      if (gap >= dot_px) { best <- cx; break }
      if (gap > best_gap) { best_gap <- gap; best <- cx }
    }
    offset[i] <- best
    placed_x <- c(placed_x, best)
    placed_y <- c(placed_y, vals[i])
  }
  g <- as.integer(df[[EXPERTISE]][rows[1]])
  swarm_x[rows] <- as.integer(df[[TASK]][rows[1]]) + (g - (n_groups + 1) / 2) * slot + offset
}
df$swarm_x <- swarm_x

p <- ggplot(df, aes(fill = .data[[EXPERTISE]], color = .data[[EXPERTISE]])) +
  geom_violin(
    aes(x = .data[[TASK]], y = .data[[RESPONSE]]),
    alpha = 0.4,
    linewidth = 0.4,
    width = violin_w * n_groups,   # position_dodge divides this among the groups
    scale = "width",
    position = position_dodge(width = dodge)
  ) +
  geom_point(
    aes(x = swarm_x, y = .data[[RESPONSE]]),
    size = 0.9,
    alpha = 0.85,
    shape = 16
  ) +
  scale_fill_manual(values = IMPRINT_PALETTE) +
  scale_color_manual(values = IMPRINT_PALETTE) +
  labs(
    title = "violin-grouped-swarm · r · ggplot2 · anyplot.ai",
    x = TASK,
    y = RESPONSE,
    fill = EXPERTISE,
    color = EXPERTISE
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major  = element_line(color = INK, linewidth = 0.1),
    panel.grid.minor  = element_blank(),
    panel.grid.major.x = element_blank(),
    axis.title        = element_text(color = INK, size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    plot.title        = element_text(color = INK, size = 12),
    legend.background = element_rect(fill = PAGE_BG, color = NA),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.title      = element_text(color = INK, size = 10),
    legend.position   = "top"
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
