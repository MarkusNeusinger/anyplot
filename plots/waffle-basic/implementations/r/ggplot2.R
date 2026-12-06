#' anyplot.ai
#' waffle-basic: Basic Waffle Chart
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(ragg)

# --- Theme tokens -----------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# --- Columns: set these to your table's column names -----------------------
DEPARTMENT <- "Department"       # role: category
SHARE      <- "Share (%)"        # role: value

# Data
# Annual department budget allocation, in percentage points (sums to 100)
set.seed(42)
df <- tibble::tibble(
  !!DEPARTMENT := c("Engineering", "Marketing", "Operations", "Sales", "R&D"),
  !!SHARE      := c(32, 24, 19, 15, 10)
)

# Plot
df[[DEPARTMENT]] <- factor(df[[DEPARTMENT]], levels = unique(df[[DEPARTMENT]]))
dept_levels <- levels(df[[DEPARTMENT]])
dept_colors <- setNames(IMPRINT_PALETTE[seq_along(dept_levels)], dept_levels)

tiles <- ifelse(is.na(df[[SHARE]]), 0, round(df[[SHARE]]))
grid_size <- ceiling(sqrt(sum(tiles)))
squares <- rep(df[[DEPARTMENT]], times = tiles)
waffle_df <- tibble::tibble(
  department = squares,
  square_idx = seq_along(squares) - 1,
  col        = square_idx %% grid_size + 1,
  row        = grid_size - square_idx %/% grid_size
)

title_text <- "Company Budget Allocation · waffle-basic · r · ggplot2 · anyplot.ai"

# --- Waffle grid ------------------------------------------------------------
legend_labels <- paste0(dept_levels, " (", df[[SHARE]], "%)")

p <- ggplot(waffle_df, aes(x = col, y = row, fill = department)) +
  geom_tile(color = PAGE_BG, linewidth = 0.6, width = 0.85, height = 0.85) +
  coord_equal(
    xlim = c(0.5, grid_size + 0.5), ylim = c(0.5, grid_size + 0.5), expand = FALSE
  ) +
  scale_fill_manual(values = dept_colors, labels = legend_labels) +
  guides(fill = guide_legend(nrow = 2, byrow = TRUE, title = NULL)) +
  labs(title = title_text) +
  theme_void(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    plot.title        = element_text(
      color = INK, size = 12, hjust = 0.5,
      margin = margin(b = 20)
    ),
    legend.position   = "bottom",
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.key.size   = unit(0.18, "in"),
    legend.key.spacing.y = unit(0.03, "in"),
    legend.margin     = margin(t = 6, b = 10),
    plot.margin       = margin(t = 20, r = 20, b = 4, l = 20)
  )

# --- Save -----------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400,
  bg       = PAGE_BG
)
