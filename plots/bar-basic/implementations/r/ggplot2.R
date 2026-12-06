#' anyplot.ai
#' bar-basic: Basic Bar Chart
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-11-30

library(ggplot2)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID_COLOR  <- adjustcolor(INK, alpha.f = 0.15)

IMPRINT_PALETTE <- c(
  "#009E73", "#C475FD", "#4467A3", "#BD8233",
  "#AE3030", "#2ABCCD", "#954477", "#99B314"
)

# Columns: set these to your table's column names
DEPARTMENT <- "Department"                    # role: category
BUDGET     <- "Annual Budget (USD Millions)"  # role: value

# Data: replace this block with your own table, for example df <- read.csv("budgets.csv", check.names = FALSE)
df <- tibble::tibble(
  !!DEPARTMENT := c(
    "Engineering", "R&D", "Operations", "Sales",
    "Marketing", "Finance", "Design", "HR"
  ),
  !!BUDGET     := c(48.5, 42.1, 35.7, 31.2, 22.8, 18.4, 14.9, 11.3)
)

# Plot: reads only df and the constants above
plot_title <- "bar-basic · r · ggplot2 · anyplot.ai"

# Keep the data's order on the axis; accent the largest bar
df[[DEPARTMENT]] <- factor(df[[DEPARTMENT]], levels = unique(df[[DEPARTMENT]]))
df$emphasis <- ifelse(df[[BUDGET]] == max(df[[BUDGET]], na.rm = TRUE), "top", "rest")

p <- ggplot(df, aes(x = .data[[DEPARTMENT]], y = .data[[BUDGET]], fill = emphasis)) +
  geom_col(width = 0.70) +
  geom_text(
    aes(label = sprintf("$%.1fM", .data[[BUDGET]])),
    vjust = -0.5,
    size  = 2.8,
    color = INK_SOFT
  ) +
  scale_fill_manual(
    values = c(
      "top"  = IMPRINT_PALETTE[1],
      "rest" = adjustcolor(IMPRINT_PALETTE[1], alpha.f = 0.6)
    ),
    guide = "none"
  ) +
  scale_y_continuous(
    expand = expansion(mult = c(0, 0.18)),
    labels = function(x) paste0("$", x, "M")
  ) +
  labs(
    title = plot_title,
    x     = DEPARTMENT,
    y     = BUDGET
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.y = element_line(color = GRID_COLOR, linewidth = 0.4),
    panel.grid.major.x = element_blank(),
    panel.grid.minor   = element_blank(),
    axis.title         = element_text(color = INK,      size = 10),
    axis.text          = element_text(color = INK_SOFT, size = 8),
    plot.title         = element_text(color = INK,      size = 12, face = "bold"),
    axis.line.x        = element_line(color = INK_SOFT, linewidth = 0.5),
    axis.line.y        = element_blank(),
    axis.ticks         = element_blank(),
    plot.margin        = margin(t = 20, r = 20, b = 10, l = 10, unit = "pt")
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
