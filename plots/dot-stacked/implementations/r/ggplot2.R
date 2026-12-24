#' anyplot.ai
#' dot-stacked: Stacked Dot Plot (Wilkinson Dot Plot) for Small Samples
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 87/100 | Created: 2026-12-24

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens
THEME    <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG  <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK      <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID     <- alpha(INK, 0.15)

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
DOT_MEANING <- "One dot is one student"
MAX_EXACT_STEPS <- 40   # up to this many recording steps across the range, stack exactly above each value
PANEL_ASPECT <- 0.46   # height / width the stacked groups may take on the landscape canvas

# Columns: set these to your table's column names
SCORE   <- "Quiz score (points out of 20)"  # role: value
SECTION <- "Course section"                 # role: group

# Data: replace this block with your own table, for example df <- read.csv("quiz.csv", check.names = FALSE)
set.seed(42)
monday   <- c(rbinom(31, size = 20, prob = 0.72), 4)
thursday <- rbinom(26, size = 20, prob = 0.55)
df <- tibble::tibble(
  !!SCORE   := c(monday, thursday),
  !!SECTION := c(rep("Monday tutorial", length(monday)), rep("Thursday tutorial", length(thursday)))
)

# Plot: reads only df and the constants above
df <- df |> filter(!is.na(.data[[SCORE]]))
values <- df[[SCORE]]
steps <- diff(sort(unique(values)))
resolution <- if (length(steps) > 0) min(steps) else 1
value_span <- diff(range(values))
exact <- value_span / resolution <= MAX_EXACT_STEPS

# Coarse values: one stack per recorded value; fine values: equal bins, a border value goes right
bin_width <- if (exact) resolution else diff(pretty(range(values), n = 25))[1]
origin <- if (exact) min(values) - bin_width / 2 else floor(min(values) / bin_width) * bin_width

counts <- df |>
  mutate(bin = floor((.data[[SCORE]] - origin) / bin_width + 1e-9)) |>
  count(.data[[SECTION]], bin)
tallest <- max(counts$n)

sections <- unique(df[[SECTION]])
section_n <- vapply(sections, \(s) sum(df[[SECTION]] %in% s), integer(1))
section_label <- sprintf("%s (n = %d)", sections, section_n)
df <- df |> mutate(label = factor(section_label[match(.data[[SECTION]], sections)], levels = section_label))

x_limits <- c(origin - bin_width, origin + (floor((max(values) - origin) / bin_width) + 2) * bin_width)
dot_scale <- min(1, PANEL_ASPECT * diff(x_limits) / (length(sections) * tallest * bin_width * 1.08))
stack_height <- tallest * bin_width * dot_scale * 1.08

unit <- if (grepl("\\(.*\\)", SCORE)) sub(".*\\((.*)\\).*", "\\1", SCORE) else ""
unit_word <- sub(" .*", "", unit)
note <- if (exact) {
  sprintf("%s · one stack per recorded value", DOT_MEANING)
} else {
  sprintf("%s · Bin width: %s %s", DOT_MEANING, format(bin_width), unit_word)
}

p <- ggplot(df, aes(x = .data[[SCORE]], fill = .data[[SECTION]])) +
  geom_hline(yintercept = 0, color = INK_SOFT, linewidth = 0.4) +
  geom_dotplot(
    method = "histodot", binwidth = bin_width, origin = origin, right = FALSE,
    stackdir = "up", stackratio = 1, dotsize = dot_scale,
    color = PAGE_BG, stroke = 0.6
  ) +
  facet_grid(rows = vars(label), switch = "y") +
  scale_fill_manual(values = IMPRINT_PALETTE, guide = "none") +
  scale_x_continuous(breaks = scales::breaks_pretty(n = 12), expand = expansion(0)) +
  scale_y_continuous(NULL, breaks = NULL, expand = expansion(0)) +
  coord_fixed(ratio = 1, xlim = x_limits, ylim = c(0, stack_height), clip = "off") +
  labs(
    title = "dot-stacked · r · ggplot2 · anyplot.ai",
    subtitle = note,
    x = SCORE
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.x = element_line(color = GRID, linewidth = 0.3),
    panel.grid.minor   = element_blank(),
    panel.grid.major.y = element_blank(),
    panel.spacing.y    = unit(0.25, "in"),
    strip.placement    = "outside",
    strip.text.y.left  = element_text(angle = 0, hjust = 1, vjust = 0, color = INK, size = 10, face = "bold"),
    axis.title.x       = element_text(color = INK, size = 10, margin = margin(t = 8)),
    axis.text.x        = element_text(color = INK_SOFT, size = 8),
    axis.line.x        = element_line(color = INK_SOFT),
    plot.title         = element_text(color = INK, size = 12, face = "bold"),
    plot.subtitle      = element_text(color = INK_SOFT, size = 9, margin = margin(b = 10)),
    plot.margin        = margin(16, 24, 12, 16)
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
