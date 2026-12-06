#' anyplot.ai
#' heatmap-calendar: Basic Calendar Heatmap
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(tibble)
library(ragg)

# --- Theme tokens ------------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Imprint sequential ramp for filled cells ("fields" stops, per theme)
SEQ_FIELDS <- if (THEME == "light") {
  list(colours = c("#66E2B2", "#009E73", "#024582", "#351E45"), values = c(0, 0.369, 0.803, 1))
} else {
  list(colours = c("#404C02", "#009E73", "#CDD9FF"), values = c(0, 0.487, 1))
}

# Columns: set these to your table's column names
DATE    <- "Date"             # role: date
COMMITS <- "Commits (count)"  # role: value

# Data: replace this block with your own table, for example df <- read.csv("commits.csv", check.names = FALSE)
set.seed(42)
dates <- seq(as.Date("2025-01-01"), as.Date("2025-12-31"), by = "day")
n <- length(dates)
weekday_num <- as.integer(format(dates, "%u")) # 1 = Mon ... 7 = Sun
seasonal_wave <- 1 + 0.5 * sin(2 * pi * seq_len(n) / n) # busier toward year-end
base_lambda <- ifelse(weekday_num %in% 6:7, 1.2, 6.0) * seasonal_wave
commits <- rpois(n, lambda = base_lambda)
# A handful of days have no recorded activity (tracker offline)
commits[sample.int(n, size = round(0.03 * n))] <- NA_integer_
df <- tibble::tibble(
  !!DATE    := dates,
  !!COMMITS := commits
)

# Plot: reads only df and the constants above
# Calendar position of each day: weekday row, week-in-month column, month facet
day_labels <- c("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
cal <- tibble(
  date = df[[DATE]],
  commits = df[[COMMITS]],
  month_label = factor(format(df[[DATE]], "%b"), levels = month.abb),
  day_of_month = as.integer(format(df[[DATE]], "%d")),
  weekday_num = as.integer(format(df[[DATE]], "%u"))
) %>%
  mutate(
    day_label = factor(day_labels[weekday_num], levels = rev(day_labels)),
    week_in_month = (day_of_month - 1 + (weekday_num - day_of_month) %% 7) %/% 7 + 1
  )

# Peak-activity callout: busiest month + single-day high
month_totals <- cal %>%
  group_by(month_label) %>%
  summarise(total = sum(commits, na.rm = TRUE), .groups = "drop")
peak_month_row <- month_totals %>% slice_max(total, n = 1, with_ties = FALSE)
peak_month     <- peak_month_row$month_label
peak_panel     <- tibble(month_label = peak_month)

peak_day <- cal %>%
  filter(!is.na(commits)) %>%
  slice_max(commits, n = 1, with_ties = FALSE)

subtitle_str <- sprintf(
  "Busiest month: %s (%d commits) · single-day high: %d on %s",
  peak_month, peak_month_row$total, peak_day$commits, format(peak_day$date, "%b %d")
)

title_str <- "heatmap-calendar · r · ggplot2 · anyplot.ai"

p <- ggplot(cal, aes(x = week_in_month, y = day_label, fill = commits)) +
  geom_rect(
    data = peak_panel, aes(xmin = -Inf, xmax = Inf, ymin = -Inf, ymax = Inf),
    inherit.aes = FALSE, fill = IMPRINT_PALETTE[1], alpha = 0.10
  ) +
  geom_tile(
    data = \(d) filter(d, !is.na(commits)),
    color = PAGE_BG, linewidth = 0.9, width = 0.85, height = 0.8
  ) +
  geom_tile(
    data = \(d) filter(d, is.na(commits)), aes(color = "No data"),
    fill = INK_MUTED, linewidth = 0.9, width = 0.85, height = 0.8
  ) +
  geom_tile(
    data = peak_day, aes(x = week_in_month, y = day_label),
    inherit.aes = FALSE, fill = NA, color = INK, linewidth = 1.1,
    width = 0.85, height = 0.8
  ) +
  scale_fill_gradientn(
    colours = SEQ_FIELDS$colours, values = SEQ_FIELDS$values,
    name = COMMITS, guide = guide_colorbar(
      order = 1, ticks = FALSE,
      theme = theme(legend.key.width = unit(14, "lines"), legend.key.height = unit(0.6, "lines"))
    )
  ) +
  # Missing days: the tile border is the page colour, the key shows the grey fill
  scale_color_manual(values = c("No data" = PAGE_BG), name = NULL,
                     guide = guide_legend(
                       order = 2,
                       theme = theme(legend.key.width = unit(1.2, "lines"), legend.key.height = unit(1.2, "lines"))
                     )) +
  scale_x_continuous(breaks = NULL) +
  facet_wrap(~month_label, ncol = 4) +
  labs(title = title_str, subtitle = subtitle_str, x = NULL, y = NULL) +
  theme_minimal(base_size = 8) +
  theme(
    aspect.ratio      = 7 / 6,
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid        = element_blank(),
    panel.spacing     = unit(1.1, "lines"),
    axis.ticks        = element_blank(),
    axis.text.y       = element_text(color = INK_SOFT, size = 8),
    strip.background  = element_rect(fill = ELEVATED_BG, color = NA),
    strip.text        = element_text(color = INK, size = 9, face = "bold"),
    plot.title        = element_text(color = INK, size = 13, face = "bold", hjust = 0),
    plot.subtitle     = element_text(color = INK_SOFT, size = 8.5, hjust = 0,
                                      margin = margin(t = 2, b = 8)),
    legend.position   = "bottom",
    legend.background = element_rect(fill = PAGE_BG, color = NA),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.title      = element_text(color = INK, size = 10),    plot.margin       = margin(t = 12, r = 16, b = 10, l = 10)
  )

# Save
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)
