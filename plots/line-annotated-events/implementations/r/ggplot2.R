#' anyplot.ai
#' line-annotated-events: Annotated Line Plot with Event Markers
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-09-05

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)

# Imprint palette
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")
BRAND <- IMPRINT_PALETTE[1]
EVENT_COLOR <- IMPRINT_PALETTE[2]

# Columns: set these to your table's column names
DATE        <- "Trading Date (2024)"  # role: date
CLOSE       <- "Closing Price"        # role: value
EVENT_DATE  <- "Event date"           # role: event_date
EVENT_LABEL <- "Event"                # role: event_label

# Data: replace this block with your own table, for example df <- read.csv("prices.csv", check.names = FALSE)
set.seed(42)
trading_days <- seq(as.Date("2024-01-02"), as.Date("2024-12-20"), by = "day")
trading_days <- trading_days[!weekdays(trading_days) %in% c("Saturday", "Sunday")]
daily_returns <- rnorm(length(trading_days), mean = 0.0006, sd = 0.016)
events <- c("2024-02-01" = "Q4'23 Earnings Beat", "2024-04-25" = "Q1 Earnings Miss",
            "2024-07-24" = "Q2 Earnings Beat", "2024-09-10" = "New Product Launch",
            "2024-10-30" = "Q3 Earnings Beat")
is_event <- match(as.character(trading_days), names(events))
df <- tibble::tibble(
  !!DATE        := trading_days,
  !!CLOSE       := 148 * cumprod(1 + daily_returns),
  !!EVENT_DATE  := dplyr::if_else(is.na(is_event), as.Date(NA), trading_days),
  !!EVENT_LABEL := unname(events)[is_event]
)

# Plot: reads only df and the constants above
price_range <- range(df[[CLOSE]], na.rm = TRUE)
span        <- diff(price_range)
label_row_gap <- span * 0.10
label_base_y  <- price_range[2] + span * 0.05

events_df <- df |>
  filter(!is.na(.data[[EVENT_DATE]])) |>
  mutate(
    label_y  = label_base_y + (row_number() %% 2 == 0) * label_row_gap,
    leader_y = label_y - span * 0.02
  )

title_text <- "line-annotated-events · r · ggplot2 · anyplot.ai"

p <- ggplot() +
  geom_vline(
    data = events_df, aes(xintercept = .data[[EVENT_DATE]]),
    color = INK_SOFT, linewidth = 0.4, linetype = "dashed", alpha = 0.6
  ) +
  geom_line(
    data = df, aes(x = .data[[DATE]], y = .data[[CLOSE]]),
    color = BRAND, linewidth = 1.0
  ) +
  geom_segment(
    data = events_df,
    aes(x = .data[[EVENT_DATE]], xend = .data[[EVENT_DATE]],
        y = .data[[CLOSE]], yend = leader_y),
    color = EVENT_COLOR, linewidth = 0.5
  ) +
  geom_point(
    data = events_df,
    aes(x = .data[[EVENT_DATE]], y = .data[[CLOSE]]),
    color = EVENT_COLOR, size = 2.8
  ) +
  geom_label(
    data = events_df,
    aes(x = .data[[EVENT_DATE]], y = label_y, label = .data[[EVENT_LABEL]]),
    color = INK, fill = ELEVATED_BG, border.colour = INK_SOFT, size = 3.5,
    hjust = 0.5, vjust = 0, lineheight = 0.9,
    linewidth = 0.2, label.padding = unit(0.22, "lines"),
    label.r = unit(0.08, "lines")
  ) +
  scale_y_continuous(
    labels = scales::dollar_format(),
    expand = expansion(mult = c(0.06, 0.20))
  ) +
  scale_x_date(date_labels = "%b", date_breaks = "2 months") +
  labs(title = title_text, x = DATE, y = CLOSE) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.y = element_line(color = GRID, linewidth = 0.3),
    panel.grid.minor   = element_blank(),
    panel.grid.major.x = element_blank(),
    axis.title         = element_text(color = INK, size = 10),
    axis.text          = element_text(color = INK_SOFT, size = 8),
    axis.line          = element_line(color = INK_SOFT),
    axis.ticks         = element_blank(),
    plot.title         = element_text(color = INK, size = 12),
    plot.margin        = margin(t = 10, r = 16, b = 8, l = 8)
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
