#' anyplot.ai
#' histogram-overlapping: Overlapping Histograms
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)  # INK at 15 %, the style guide's grid tone
# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
COMPLETION_TIME <- "Task Completion Time (seconds)"  # role: values
DESIGN          <- "UI design"                       # role: group

# Data: replace this block with your own table, for example df <- read.csv("tasks.csv", check.names = FALSE)
set.seed(42)
n <- 200
df <- tibble::tibble(
  !!COMPLETION_TIME := c(
    rnorm(n, mean = 45, sd = 8),
    rnorm(n, mean = 39, sd = 7),
    rnorm(n, mean = 51, sd = 9)
  ),
  !!DESIGN := rep(c("Design A", "Design B", "Design C"), each = n)
)

# Plot: reads only df and the constants above
df[[DESIGN]] <- factor(df[[DESIGN]], levels = unique(df[[DESIGN]]))
groups <- levels(df[[DESIGN]])
binwidth <- diff(range(df[[COMPLETION_TIME]], na.rm = TRUE)) / 28

# The group with the lowest mean gets the dashed reference line and the callout
group_means <- tapply(df[[COMPLETION_TIME]], df[[DESIGN]], mean, na.rm = TRUE)
fastest <- names(group_means)[which.min(group_means)]
fastest_mean <- as.numeric(group_means[fastest])
fastest_color <- IMPRINT_PALETTE[match(fastest, groups)]

p <- ggplot(df, aes(x = .data[[COMPLETION_TIME]], fill = .data[[DESIGN]])) +
  geom_histogram(
    position  = "identity",
    binwidth  = binwidth,
    alpha     = 0.5,
    color     = INK_SOFT,
    linewidth = 0.15
  ) +
  geom_vline(
    xintercept = fastest_mean,
    color      = fastest_color,
    linetype   = "dashed",
    linewidth  = 0.6
  ) +
  annotate(
    "text",
    x        = fastest_mean,
    y        = Inf,
    label    = sprintf("%s: fastest avg (%.0fs)", fastest, fastest_mean),
    hjust    = -0.05,
    vjust    = 1.6,
    size     = 3,
    fontface = "bold",
    color    = fastest_color
  ) +
  scale_fill_manual(values = IMPRINT_PALETTE) +
  scale_y_continuous(expand = expansion(mult = c(0, 0.08))) +
  labs(
    title = "histogram-overlapping · r · ggplot2 · anyplot.ai",
    x     = COMPLETION_TIME,
    y     = "Number of Users",
    fill  = DESIGN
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
    legend.position    = "right",
    legend.title       = element_text(color = INK, size = 10),
    legend.text        = element_text(color = INK_SOFT, size = 8),
    legend.background  = element_blank(),
    legend.key         = element_blank()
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
