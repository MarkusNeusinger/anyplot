#' anyplot.ai
#' box-notched: Notched Box Plot
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 85/100 | Updated: 2026-12-06

library(ggplot2)
library(ragg)

# Theme tokens
THEME    <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG  <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK      <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID     <- alpha(INK, 0.15)  # INK at 15 %, the style guide's grid tone

# Imprint palette
IMPRINT_PALETTE <- c(
  "#009E73",  # 1 - brand green
  "#C475FD",  # 2 - lavender
  "#4467A3",  # 3 - blue
  "#BD8233",  # 4 - ochre
  "#AE3030",  # 5 - matte red
  "#2ABCCD",  # 6 - cyan
  "#954477",  # 7 - rose
  "#99B314"   # 8 - lime
)

# Columns: set these to your table's column names
DEPARTMENT <- "Department"            # role: category
SALARY     <- "Annual Salary (USD)"   # role: value

# Data: replace this block with your own table, for example df <- read.csv("salaries.csv", check.names = FALSE)
# Sample sizes vary on purpose: the smaller Marketing team (n = 45) shows a
# visibly wider notch than the larger departments.
set.seed(42)
df <- tibble::tibble(
  !!DEPARTMENT := rep(c("Engineering", "Sales", "Finance", "Support", "Marketing"),
                      times = c(180, 150, 90, 110, 45)),
  !!SALARY := c(
    rnorm(180, mean = 95000, sd = 18000),
    rnorm(150, mean = 78000, sd = 22000),
    rnorm(90, mean = 88000, sd = 12000),
    rnorm(110, mean = 55000, sd = 10000),
    rnorm(45, mean = 68000, sd = 15000)
  )
)

# Plot: reads only df and the constants above
# Order categories by descending median so adjacent notches are easy to compare
df[[DEPARTMENT]] <- reorder(factor(df[[DEPARTMENT]], levels = unique(df[[DEPARTMENT]])),
                            -df[[SALARY]], FUN = median)
p <- ggplot(df, aes(x = .data[[DEPARTMENT]], y = .data[[SALARY]], fill = .data[[DEPARTMENT]])) +
  geom_boxplot(
    notch = TRUE,
    notchwidth = 0.6,
    color = INK_SOFT,
    linewidth = 0.5,
    staplewidth = 0.4,
    outlier.size = 2.2,
    outlier.alpha = 0.6
  ) +
  scale_fill_manual(values = rep_len(IMPRINT_PALETTE, nlevels(df[[DEPARTMENT]]))) +
  scale_y_continuous(
    breaks = scales::breaks_pretty(n = 8),
    labels = scales::dollar_format(scale = 1e-3, suffix = "k")
  ) +
  labs(
    title = "box-notched · r · ggplot2 · anyplot.ai",
    x = DEPARTMENT,
    y = SALARY
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.x = element_blank(),
    panel.grid.minor   = element_blank(),
    panel.grid.major.y = element_line(color = GRID, linewidth = 0.3),
    axis.title         = element_text(color = INK, size = 10),
    axis.text          = element_text(color = INK_SOFT, size = 8),
    axis.line          = element_line(color = INK_SOFT),
    plot.title         = element_text(color = INK, size = 12),
    legend.position    = "none"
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
