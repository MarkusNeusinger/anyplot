#' anyplot.ai
#' count-basic: Basic Count Plot
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-11-30

library(ggplot2)
library(dplyr)
library(scales)
library(ragg)

# --- Theme tokens -----------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")
BAR_FILL    <- IMPRINT_PALETTE[1]
# Bar outline in the ink token
BAR_EDGE    <- INK
# Faint gridline tone -- ggplot2 has no grid alpha, so blend INK ~15% into
# PAGE_BG instead of using full-opacity INK (which reads as bold as the axis).
GRID_COLOR  <- colorRampPalette(c(PAGE_BG, INK))(100)[15]

# Columns: set these to your table's column names
RESPONSE <- "Survey Response"  # role: category

# Data: replace this block with your own table, for example df <- read.csv("survey.csv", check.names = FALSE)
set.seed(42)
# Raw, uncounted survey responses -- ggplot2's geom_bar() tallies them itself.
support_levels <- c(
  "Strongly Agree", "Agree", "Neutral", "Disagree", "Strongly Disagree"
)
response_weights <- c(0.32, 0.30, 0.19, 0.13, 0.06)
survey_responses <- sample(
  support_levels,
  size = 480,
  replace = TRUE,
  prob = response_weights
)
# Order categories by descending frequency for readability
freq_order <- names(sort(table(survey_responses), decreasing = TRUE))
df <- tibble::tibble(
  !!RESPONSE := factor(survey_responses, levels = freq_order)
)

# Plot: reads only df and the constants above
n_total <- nrow(df)
title_text <- "count-basic · r · ggplot2 · anyplot.ai"

# geom_bar() and geom_text(stat = "count") tally the raw responses themselves
p <- ggplot(df, aes(x = .data[[RESPONSE]])) +
  geom_bar(width = 0.62, fill = BAR_FILL, color = BAR_EDGE, linewidth = 0.4) +
  geom_text(
    stat = "count",
    aes(
      label = paste0(
        after_stat(count), " (",
        scales::percent(after_stat(count) / n_total, accuracy = 1), ")"
      ),
      # Most-frequent bar's label is bold and larger
      fontface = ifelse(after_stat(count) == max(after_stat(count)), "bold", "plain"),
      size     = ifelse(after_stat(count) == max(after_stat(count)), 3.8, 3.2)
    ),
    vjust = -0.7,
    color = INK
  ) +
  scale_size_identity() +
  # Headroom above the tallest bar for its label
  scale_y_continuous(expand = expansion(mult = c(0, 0.12))) +
  labs(
    title    = title_text,
    subtitle = sprintf("Employee survey: \"I would recommend this workplace\", n = %d", n_total),
    x = RESPONSE,
    y = "Count"
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.x = element_blank(),
    panel.grid.minor   = element_blank(),
    panel.grid.major.y = element_line(color = GRID_COLOR, linewidth = 0.3),
    axis.title        = element_text(color = INK, size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 9),
    axis.text.x       = element_text(margin = margin(t = 6)),
    axis.ticks         = element_blank(),
    axis.line.x        = element_line(color = INK_SOFT, linewidth = 0.3),
    plot.title        = element_text(color = INK, size = 12, face = "bold"),
    plot.subtitle     = element_text(color = INK_SOFT, size = 8.5, margin = margin(b = 8)),
    # Title and subtitle flush to the full plot width
    plot.title.position = "plot",
    plot.margin          = margin(t = 14, r = 18, b = 10, l = 10)
  )

# --- Save -------------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)
