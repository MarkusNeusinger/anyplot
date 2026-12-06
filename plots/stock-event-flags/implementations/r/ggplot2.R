#' anyplot.ai
#' stock-event-flags: Stock Chart with Event Flags
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-11-26

library(ggplot2)
library(dplyr)
library(scales)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID_COLOR  <- adjustcolor(INK, alpha.f = 0.15)

IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
EVENT_COLORS <- c(
  "Earnings" = IMPRINT_PALETTE[3],  # blue: financial results
  "Dividend" = IMPRINT_PALETTE[4],  # ochre: income
  "News"     = IMPRINT_PALETTE[2],  # lavender: analyst / market news
  "Launch"   = IMPRINT_PALETTE[6]   # cyan: product / tech
)
EVENT_SHAPES <- c("Earnings" = 17L, "Dividend" = 15L, "News" = 19L, "Launch" = 18L)
EARNINGS     <- "Earnings"  # the event type that gets a shaded window and a reaction check
MISS_WORD    <- "Miss"     # an earnings label containing this word is a miss
BAND_DAYS    <- 8 # earnings window: calendar days either side of a release
AFTER_DAYS   <- 20  # window after an earnings release used to judge the reaction

# Columns: set these to your table's column names
DATE        <- "Date"                # role: date
CLOSE       <- "Close Price (USD)"   # role: close
EVENT_DATE  <- "Event date"          # role: event_date
EVENT_TYPE  <- "Event"               # role: event_type
EVENT_LABEL <- "Event label"         # role: event_label

# Data: replace this block with your own table, for example df <- read.csv("prices.csv", check.names = FALSE)
set.seed(42)
all_days     <- seq(as.Date("2023-01-03"), as.Date("2023-12-29"), by = "day")
trading_days <- all_days[!weekdays(all_days) %in% c("Saturday", "Sunday")]
trading_days <- trading_days[seq_len(190)]
returns      <- rnorm(190, mean = 0.0005, sd = 0.015)
event_days   <- as.Date(c("2023-02-01", "2023-03-15", "2023-05-02",
                          "2023-06-20", "2023-07-27", "2023-08-15", "2023-09-06"))
event_row    <- match(event_days, trading_days)
event_types  <- rep(NA_character_, 190)
event_labels <- rep(NA_character_, 190)
event_dates  <- as.Date(rep(NA_real_, 190))
event_dates[event_row]  <- event_days
event_types[event_row]  <- c("Earnings", "Dividend", "Earnings", "News", "Earnings", "Launch", "Dividend")
event_labels[event_row] <- c("Q4 Beat", "Div $0.25", "Q1 Beat", "Upgrade", "Q2 Miss", "New Model", "Div $0.28")
df <- tibble::tibble(
  !!DATE        := trading_days,
  !!CLOSE       := 150 * cumprod(1 + returns),
  !!EVENT_DATE  := event_dates,
  !!EVENT_TYPE  := event_types,
  !!EVENT_LABEL := event_labels
)

# Plot: reads only df and the constants above
price_max   <- max(df[[CLOSE]], na.rm = TRUE)
price_range <- price_max - min(df[[CLOSE]], na.rm = TRUE)
y_ceiling   <- price_max + price_range * 0.36

# Events stagger in two rows above the price to keep neighbouring flags apart
events <- df |>
  filter(!is.na(.data[[EVENT_DATE]])) |>
  mutate(
    row_alt = row_number() %% 2,
    flag_y  = price_max + price_range * (0.11 + row_alt * 0.09)
  )

# Event types without a semantic color fall back to the palette in order
types       <- unique(events[[EVENT_TYPE]])
type_colors <- setNames(IMPRINT_PALETTE[seq_along(types)], types)
known       <- intersect(types, names(EVENT_COLORS))
type_colors[known] <- EVENT_COLORS[known]
type_shapes <- setNames(rep(16L, length(types)), types)
type_shapes[intersect(types, names(EVENT_SHAPES))] <- EVENT_SHAPES[intersect(types, names(EVENT_SHAPES))]

# Earnings-season bands around each earnings release
earnings_dates <- events[[EVENT_DATE]][events[[EVENT_TYPE]] == EARNINGS]
earnings_bands <- data.frame(xmin = earnings_dates - BAND_DAYS, xmax = earnings_dates + BAND_DAYS)

# Emphasis: an earnings miss, drawn only when the price is lower AFTER_DAYS trading days later
earn_rows  <- which(!is.na(df[[EVENT_DATE]]) & df[[EVENT_TYPE]] == EARNINGS &
                      grepl(MISS_WORD, df[[EVENT_LABEL]], fixed = TRUE))
reaction   <- df[[CLOSE]][pmin(earn_rows + AFTER_DAYS, nrow(df))] / df[[CLOSE]][earn_rows] - 1
miss_idx   <- earn_rows[which.min(reaction)]
miss_row   <- events[events[[EVENT_DATE]] %in% df[[EVENT_DATE]][miss_idx], ]
miss_date  <- miss_row[[EVENT_DATE]]
miss_close <- miss_row[[CLOSE]]
miss_layers <- if (length(earn_rows) > 0 && min(reaction) < 0) list(
  # Emphasis ring on the worst earnings reaction: matte red signals the loss
  geom_point(
    data = miss_row,
    aes(x = .data[[EVENT_DATE]], y = flag_y),
    shape = 1, size = 6.5, color = IMPRINT_PALETTE[5], stroke = 1.2,
    inherit.aes = FALSE
  ),
  # Curved arrow callout pointing to the price at that release
  annotate(
    "curve",
    x    = miss_date - 6,
    xend = miss_date + 1,
    y    = miss_close - price_range * 0.08,
    yend = miss_close - price_range * 0.01,
    color     = IMPRINT_PALETTE[5],
    linewidth = 0.5,
    curvature = 0.3,
    arrow = arrow(length = unit(0.06, "inches"), type = "closed")
  ),
  annotate(
    "text",
    x     = miss_date - 7,
    y     = miss_close - price_range * 0.10,
    label = "Decline\nfollows miss",
    color = IMPRINT_PALETTE[5],
    size  = 2.7,
    hjust = 1,
    vjust = 1,
    fontface = "italic"
  )
)

title_str <- "stock-event-flags · r · ggplot2 · anyplot.ai"

p <- ggplot() +
  # Subtle earnings-window shading — highlights the quarterly reporting cadence
  geom_rect(
    data = earnings_bands,
    aes(xmin = xmin, xmax = xmax, ymin = -Inf, ymax = Inf),
    fill = IMPRINT_PALETTE[3], alpha = 0.06, inherit.aes = FALSE
  ) +
  # Price line (first categorical series = brand green)
  geom_line(
    data      = df,
    aes(x = .data[[DATE]], y = .data[[CLOSE]]),
    color     = IMPRINT_PALETTE[1],
    linewidth = 1.0
  ) +
  # Dashed connectors from price level to flag
  geom_segment(
    data      = events,
    aes(x = .data[[EVENT_DATE]], xend = .data[[EVENT_DATE]], y = .data[[CLOSE]], yend = flag_y,
        color = .data[[EVENT_TYPE]]),
    linetype  = "dashed",
    linewidth = 0.45,
    alpha     = 0.75,
    show.legend = FALSE
  ) +
  # Flag markers (shape encodes event type)
  geom_point(
    data = events,
    aes(x = .data[[EVENT_DATE]], y = flag_y, color = .data[[EVENT_TYPE]], shape = .data[[EVENT_TYPE]]),
    size = 3.5
  ) +
  # Short labels above flags (size 2.7 for mobile readability)
  geom_text(
    data  = events,
    aes(x = .data[[EVENT_DATE]], y = flag_y, label = .data[[EVENT_LABEL]], color = .data[[EVENT_TYPE]]),
    size  = 2.7,
    vjust = -1.6,
    fontface    = "bold",
    show.legend = FALSE
  ) +
  miss_layers +
  scale_color_manual(values = type_colors, name = EVENT_TYPE) +
  scale_shape_manual(values = type_shapes, name = EVENT_TYPE) +
  scale_x_date(date_breaks = "2 months", date_labels = "%b '%y") +
  scale_y_continuous(
    labels = scales::dollar_format(),
    limits = c(NA_real_, y_ceiling),
    expand = expansion(mult = c(0.04, 0.01))
  ) +
  labs(
    title = title_str,
    x     = DATE,
    y     = CLOSE
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG,      color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG,      color = NA),
    panel.grid.major.y = element_line(color = GRID_COLOR,  linewidth = 0.5),
    panel.grid.major.x = element_blank(),
    panel.grid.minor   = element_blank(),
    panel.border       = element_blank(),
    axis.line          = element_line(color = INK_SOFT,    linewidth = 0.4),
    axis.title         = element_text(color = INK,         size = 10),
    axis.text          = element_text(color = INK_SOFT,    size = 8),
    plot.title         = element_text(color = INK,         size = 12,
                                      face = "bold"),
    legend.background  = element_rect(fill = ELEVATED_BG,  color = NA,
                                      linewidth = 0.3),
    legend.key         = element_rect(fill = PAGE_BG,      color = NA),
    legend.text        = element_text(color = INK_SOFT,    size = 8),
    legend.title       = element_text(color = INK,         size = 10),
    legend.position    = "bottom",
    legend.direction   = "horizontal",
    plot.margin        = margin(15, 30, 10, 15)
  )

ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)
