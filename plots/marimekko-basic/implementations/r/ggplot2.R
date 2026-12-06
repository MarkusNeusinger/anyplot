#' anyplot.ai
#' marimekko-basic: Basic Marimekko Chart
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 86/100 | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens
THEME     <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG   <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK       <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT  <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
LABEL_INK <- "#FFFDF6"  # near-white text sits on top of every saturated fill

# Imprint palette: all eight positions, one per product line in order
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
LABEL_MIN_AREA <- 0.05  # segments covering less than this share of the grand total stay unlabeled
COLUMN_GAP     <- 0.008 # gap between columns, as a share of the grand total

# Columns: set these to your table's column names
REGION  <- "Region"                  # role: x_category
PRODUCT <- "Product line"            # role: y_category
REVENUE <- "Revenue (million USD)"   # role: value

# Data: replace this block with your own table, for example df <- read.csv("revenue.csv", check.names = FALSE)
df <- tibble::tibble(
  !!REGION  := rep(c("North America", "Asia Pacific", "Europe", "Latin America", "Middle East"), each = 4),
  !!PRODUCT := rep(c("Software", "Hardware", "Services", "Support"), times = 5),
  !!REVENUE := c(420, 310, 180, 90,
                 300, 380, 140, 60,
                 260, 240, 150, 70,
                  90, 110,  60, 30,
                  70,  90,  40, 20)
)

# Plot: reads only df and the constants above
products <- unique(df[[PRODUCT]])

# Column widths ~ total per region, widest region first
cols <- df |>
  group_by(region = .data[[REGION]]) |>
  summarise(total = sum(.data[[REVENUE]], na.rm = TRUE), .groups = "drop") |>
  arrange(desc(total)) |>
  mutate(xmax_raw = cumsum(total), xmin_raw = lag(xmax_raw, default = 0))

grand_total <- sum(cols$total)
gap <- grand_total * COLUMN_GAP
cols <- cols |>
  mutate(xmin = xmin_raw + gap, xmax = xmax_raw - gap, xmid = (xmin + xmax) / 2)

# Segment heights ~ share of the column total, stacked in the data's product order
tiles <- df |>
  mutate(region = factor(.data[[REGION]], levels = cols$region),
         product = factor(.data[[PRODUCT]], levels = products),
         value = .data[[REVENUE]]) |>
  left_join(cols, by = "region") |>
  arrange(region, product) |>
  group_by(region) |>
  mutate(
    ymax     = cumsum(value / total),
    ymin     = lag(ymax, default = 0),
    label_y  = (ymin + ymax) / 2,
    seg_area = (xmax - xmin) * (ymax - ymin)
  ) |>
  ungroup()

plot_title <- "Global Software Revenue Mix · marimekko-basic · r · ggplot2 · anyplot.ai"
title_fontsize <- max(8, round(12 * min(1, 67 / nchar(plot_title))))

p <- ggplot(tiles) +
  geom_rect(aes(xmin = xmin, xmax = xmax, ymin = ymin, ymax = ymax, fill = product),
            color = PAGE_BG, linewidth = 0.6) +
  geom_text(
    data = filter(tiles, seg_area > grand_total * LABEL_MIN_AREA),
    aes(x = xmid, y = label_y, label = paste0("$", value, "M")),
    color = LABEL_INK, size = 3.4, fontface = "bold"
  ) +
  scale_x_continuous(
    breaks = cols$xmid, labels = cols$region,
    expand = expansion(mult = c(0, 0.015))
  ) +
  scale_y_continuous(
    breaks = seq(0, 1, 0.25), labels = scales::percent_format(accuracy = 1),
    expand = expansion(mult = c(0, 0.02))
  ) +
  scale_fill_manual(values = IMPRINT_PALETTE[seq_along(products)]) +
  labs(
    title = plot_title,
    x = paste0(REGION, " (bar width ∝ total revenue)"),
    y = "Share of regional revenue (%)",
    fill = PRODUCT
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid        = element_blank(),
    axis.title        = element_text(color = INK, size = 10),
    axis.text.x       = element_text(color = INK_SOFT, size = 8.5, angle = 25, hjust = 1, vjust = 1),
    axis.text.y      = element_text(color = INK_SOFT, size = 8.5),
    axis.ticks        = element_blank(),
    axis.line         = element_blank(),
    plot.title        = element_text(color = INK, size = title_fontsize),
    plot.margin       = margin(t = 16, r = 30, b = 16, l = 16),
    legend.background = element_rect(fill = PAGE_BG, color = NA),
    legend.key        = element_rect(fill = PAGE_BG, color = NA),
    legend.key.spacing.x = unit(10, "pt"),
    legend.text       = element_text(color = INK_SOFT, size = 9),
    legend.title      = element_text(color = INK, size = 10),
    legend.position   = "top"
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
