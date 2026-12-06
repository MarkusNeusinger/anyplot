#' anyplot.ai
#' step-basic: Basic Step Plot
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 83/100 | Updated: 2026-12-06

#' anyplot.ai
#' step-basic: Basic Step Plot
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-07-25

library(ggplot2)
library(dplyr)
library(scales)
library(ragg)

# --- Theme tokens -----------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
IMPRINT_PALETTE <- c(
  "#009E73", # 1 -- first categorical series (brand green)
  "#C475FD", # 2 -- lavender
  "#4467A3", # 3 -- blue
  "#BD8233", # 4 -- ochre
  "#AE3030", # 5 -- matte red (semantic anchor for bad / loss / error)
  "#2ABCCD", # 6 -- cyan
  "#954477", # 7 -- rose
  "#99B314"  # 8 -- lime
)

# Columns: set these to your table's column names
MEETING_DATE <- "Meeting Date"    # role: x
POLICY_RATE  <- "Policy Rate (%)" # role: y

# Data: replace this block with your own table, for example df <- read.csv("rates.csv", check.names = FALSE)
# Central bank policy rate held constant between meetings, stepping up or
# down whenever the committee votes to change it.
df <- tibble::tibble(
  !!MEETING_DATE := seq(as.Date("2023-01-01"), as.Date("2024-12-01"), by = "month"),
  !!POLICY_RATE  := c(
    4.50, 4.50, 4.75, 4.75, 5.00, 5.00, 5.25, 5.25, 5.25, 5.50, 5.50, 5.50,
    5.50, 5.50, 5.50, 5.50, 5.50, 5.50, 5.25, 5.25, 5.00, 5.00, 4.75, 4.75
  )
)

# Plot: reads only df and the constants above
# Mark only the meetings that actually changed the rate
changes <- df %>%
  filter(row_number() == 1 | .data[[POLICY_RATE]] != lag(.data[[POLICY_RATE]]))

p <- ggplot(df, aes(x = .data[[MEETING_DATE]], y = .data[[POLICY_RATE]])) +
  geom_step(color = IMPRINT_PALETTE[1], linewidth = 1.2, direction = "hv") +
  geom_point(data = changes, color = IMPRINT_PALETTE[1], size = 3.8) +
  scale_x_date(date_breaks = "3 months", date_labels = "%b %Y") +
  scale_y_continuous(
    labels = function(x) paste0(x, "%"),
    expand = expansion(mult = 0.08)
  ) +
  labs(
    x = MEETING_DATE,
    y = POLICY_RATE,
    title = "Central Bank Policy Rate · step-basic · r · ggplot2 · anyplot.ai"
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.x = element_blank(),
    panel.grid.minor.x = element_blank(),
    panel.grid.minor.y = element_blank(),
    panel.grid.major.y = element_line(color = scales::alpha(INK, 0.15), linewidth = 0.6),
    axis.line         = element_line(color = INK_SOFT, linewidth = 0.4),
    axis.ticks        = element_blank(),
    axis.title        = element_text(color = INK, size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    axis.text.x       = element_text(angle = 30, hjust = 1),
    plot.title        = element_text(color = INK, size = 12, face = "plain"),
    plot.margin       = margin(t = 12, r = 20, b = 8, l = 8)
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
