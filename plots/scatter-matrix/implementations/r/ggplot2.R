#' anyplot.ai
#' scatter-matrix: Scatter Plot Matrix
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-09-09

library(ggplot2)
library(dplyr)
library(ragg)

# --- Theme tokens -----------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)  # INK at 15 %, the style guide's grid tone

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE <- c(
  "#009E73", "#C475FD", "#4467A3", "#BD8233",
  "#AE3030", "#2ABCCD", "#954477", "#99B314"
)

# Columns: set these to your table's column names
VARIABLES <- c("Sepal Length (cm)", "Sepal Width (cm)", "Petal Length (cm)", "Petal Width (cm)")  # role: variable_
SPECIES   <- "Species"  # role: group

# Data: replace this block with your own table, for example df <- read.csv("flowers.csv", check.names = FALSE)
# Four flower measurements from the classic iris dataset, compared pairwise
# across the three species so correlations and cluster separation both show.
set.seed(42)
df <- tibble::as_tibble(setNames(iris, c(VARIABLES, SPECIES)))

# Plot: reads only df and the constants above
df[[SPECIES]] <- factor(df[[SPECIES]], levels = unique(df[[SPECIES]]))
groups <- levels(df[[SPECIES]])

# Off-diagonal cells: every ordered pair of variables, one row per observation.
pairs_df <- bind_rows(lapply(VARIABLES, function(rv) {
  bind_rows(lapply(setdiff(VARIABLES, rv), function(cv) {
    tibble::tibble(
      row_var = factor(rv, levels = VARIABLES),
      col_var = factor(cv, levels = VARIABLES),
      x       = df[[cv]],
      y       = df[[rv]],
      group   = df[[SPECIES]]
    )
  }))
}))

# Diagonal cells: per-group KDE over the variable's own range, normalized to
# each group's own peak so every curve reaches the same relative height, then
# rescaled into the row's data-value range so it shares the row's y-scale.
diag_df <- bind_rows(lapply(VARIABLES, function(v) {
  var_range <- range(df[[v]], na.rm = TRUE)
  bind_rows(lapply(groups, function(g) {
    d <- density(df[[v]][df[[SPECIES]] == g], from = var_range[1], to = var_range[2], na.rm = TRUE)
    tibble::tibble(
      x       = d$x,
      group   = factor(g, levels = groups),
      row_var = factor(v, levels = VARIABLES),
      col_var = factor(v, levels = VARIABLES),
      ymin    = var_range[1],
      ymax    = var_range[1] + d$y / max(d$y) * diff(var_range) * 0.9
    )
  }))
}))

p <- ggplot() +
  geom_point(
    data  = pairs_df,
    aes(x = x, y = y, color = group),
    size = 1.3, alpha = 0.6
  ) +
  geom_ribbon(
    data  = diag_df,
    aes(x = x, ymin = ymin, ymax = ymax, fill = group, color = group, group = group),
    alpha = 0.35, linewidth = 0.5
  ) +
  facet_grid(row_var ~ col_var, scales = "free", switch = "both") +
  scale_color_manual(values = IMPRINT_PALETTE) +
  scale_fill_manual(values = IMPRINT_PALETTE) +
  labs(
    title = "scatter-matrix · r · ggplot2 · anyplot.ai",
    x = NULL, y = NULL, color = SPECIES, fill = SPECIES
  ) +
  theme_minimal(base_size = 7) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major   = element_line(color = GRID, linewidth = 0.2),
    panel.grid.minor   = element_blank(),
    panel.spacing      = unit(0.4, "lines"),
    axis.title         = element_blank(),
    axis.text          = element_text(color = INK_SOFT, size = 6.5),
    axis.ticks         = element_line(color = INK_SOFT, linewidth = 0.2),
    strip.placement    = "outside",
    strip.background   = element_rect(fill = ELEVATED_BG, color = NA),
    strip.text         = element_text(color = INK, size = 8, face = "plain"),
    plot.title         = element_text(color = INK, size = 12, face = "bold", hjust = 0.5),
    legend.position    = "bottom",
    legend.background  = element_rect(fill = ELEVATED_BG, color = NA),
    legend.text        = element_text(color = INK_SOFT, size = 8),
    legend.title       = element_text(color = INK, size = 9)
  )

# --- Save -------------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)
