#' anyplot.ai
#' timeline-basic: Event Timeline
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 85/100 | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens
THEME    <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG  <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK      <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID     <- alpha(INK, 0.15)

# Imprint palette: all eight positions, one per category in order
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
DATE     <- "Date"      # role: date
EVENT    <- "Event"     # role: event
CATEGORY <- "Category"  # role: category

# Data: replace this block with your own table, for example df <- read.csv("milestones.csv", check.names = FALSE)
df <- tibble::tibble(
  !!DATE := as.Date(c(
    "2018-03-01", "2018-09-15", "2019-05-01", "2019-11-20",
    "2020-04-01", "2020-10-05", "2021-06-15", "2021-12-01",
    "2022-03-10", "2022-08-20", "2023-02-14", "2023-09-01",
    "2024-05-15"
  )),
  !!EVENT := c(
    "Company Founded", "Seed Funding", "MVP Launch", "Series A",
    "10th Employee", "Mobile App Launch", "European Expansion", "Series B",
    "100th Employee", "Enterprise Tier Launch", "Asia-Pacific Expansion",
    "Series C", "IPO Announcement"
  ),
  !!CATEGORY := factor(
    c(
      "Team", "Funding", "Product", "Funding",
      "Team", "Product", "Expansion", "Funding",
      "Team", "Product", "Expansion", "Funding", "Funding"
    ),
    levels = c("Team", "Product", "Funding", "Expansion")
  )
)

# Plot: reads only df and the constants above
if (!is.factor(df[[CATEGORY]])) {
  df[[CATEGORY]] <- factor(df[[CATEGORY]], levels = unique(df[[CATEGORY]]))
}

events <- df |>
  arrange(.data[[DATE]]) |>
  mutate(
    above = row_number() %% 2 == 1,
    label = paste0(.data[[EVENT]], "\n", format(.data[[DATE]], "%b %Y"))
  ) |>
  group_by(above) |>
  mutate(tier = (row_number() - 1) %% 3 + 1) |>
  ungroup() |>
  mutate(label_y = (0.9 + (tier - 1) * 0.7) * ifelse(above, 1, -1))

y_limit <- max(abs(events$label_y)) * 1.17

p <- ggplot(events) +
  geom_hline(yintercept = 0, color = INK_SOFT, linewidth = 0.4) +
  geom_segment(
    aes(x = .data[[DATE]], xend = .data[[DATE]], y = 0, yend = label_y, color = .data[[CATEGORY]]),
    linewidth = 0.7
  ) +
  geom_point(
    aes(x = .data[[DATE]], y = 0, color = .data[[CATEGORY]]),
    size = 3.2
  ) +
  geom_text(
    aes(
      x = .data[[DATE]], y = label_y, label = label,
      vjust = ifelse(above, -0.15, 1.15)
    ),
    color = INK, size = 3, lineheight = 0.95, fontface = "plain"
  ) +
  scale_color_manual(values = IMPRINT_PALETTE, name = CATEGORY) +
  scale_x_date(date_breaks = "1 year", date_labels = "%Y") +
  scale_y_continuous(limits = c(-y_limit, y_limit)) +
  labs(
    title = "Company Milestones · timeline-basic · r · ggplot2 · anyplot.ai",
    x = "Year",
    y = NULL
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background     = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background    = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.x  = element_line(color = GRID, linewidth = 0.2),
    panel.grid.minor.x  = element_blank(),
    panel.grid.major.y  = element_blank(),
    panel.grid.minor.y  = element_blank(),
    axis.title.x        = element_text(color = INK, size = 10),
    axis.text.x         = element_text(color = INK_SOFT, size = 8),
    axis.title.y        = element_blank(),
    axis.text.y         = element_blank(),
    axis.ticks          = element_blank(),
    plot.title          = element_text(color = INK, size = 12),
    legend.position     = "bottom",
    legend.background   = element_rect(fill = PAGE_BG, color = NA),
    legend.text         = element_text(color = INK_SOFT, size = 8),
    legend.title        = element_text(color = INK, size = 10),
    plot.margin         = margin(t = 12, r = 20, b = 8, l = 20)
  ) +
  coord_cartesian(clip = "off")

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
