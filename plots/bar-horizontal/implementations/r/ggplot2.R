#' anyplot.ai
#' bar-horizontal: Horizontal Bar Chart
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-08-05

library(ggplot2)
library(ragg)

# --- Theme tokens -----------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)  # INK at 15 %, the style guide's grid tone
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")
BRAND <- IMPRINT_PALETTE[1]  # Imprint palette position 1, always the first series

# Columns: set these to your table's column names
ARRANGEMENT <- "Work arrangement"        # role: category
SHARE       <- "Share of Respondents (%)"  # role: value

# Data: replace this block with your own table, for example df <- read.csv("survey.csv", check.names = FALSE)
# Survey: "What best describes your current work arrangement?"
set.seed(42)
df <- tibble::tibble(
  !!ARRANGEMENT := c(
    "Fully remote",
    "Hybrid, 2-3 days in office",
    "Fully in-office",
    "Hybrid, 4 days in office",
    "Flexible, self-directed schedule",
    "Compressed four-day workweek",
    "Job-share arrangement"
  ),
  !!SHARE := c(34.5, 24.8, 18.3, 12.1, 6.4, 2.7, 1.2)
)

# Plot: reads only df and the constants above
df$is_top <- df[[SHARE]] == max(df[[SHARE]], na.rm = TRUE)
label_gap <- max(df[[SHARE]], na.rm = TRUE) * 0.02

plot_title <- "Preferred Work Arrangement Survey · bar-horizontal · r · ggplot2 · anyplot.ai"
title_n <- nchar(plot_title)
title_ratio <- if (title_n > 67) 67 / title_n else 1.0
title_fontsize <- max(8, round(12 * title_ratio))

p <- ggplot(df, aes(x = reorder(.data[[ARRANGEMENT]], .data[[SHARE]]), y = .data[[SHARE]])) +
  geom_col(fill = BRAND, width = 0.7) +
  geom_text(
    aes(y = .data[[SHARE]] + label_gap, label = paste0(.data[[SHARE]], "%"),
        fontface = ifelse(is_top, "bold", "plain")),
    hjust = 0, size = 3.2, color = INK
  ) +
  scale_y_continuous(expand = expansion(mult = c(0, 0.16))) +
  coord_flip(clip = "off") +
  labs(
    title = plot_title,
    x = NULL,
    y = SHARE
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.y = element_blank(),
    panel.grid.major.x = element_line(color = GRID, linewidth = 0.3),
    panel.grid.minor   = element_blank(),
    axis.ticks         = element_blank(),
    axis.title.x       = element_text(color = INK, size = 10, margin = margin(t = 10)),
    axis.text.x        = element_text(color = INK_SOFT, size = 8),
    axis.text.y        = element_text(color = INK, size = 9),
    plot.title         = element_text(color = INK, size = title_fontsize, margin = margin(b = 14)),
    plot.margin        = margin(t = 16, r = 40, b = 12, l = 12)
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
