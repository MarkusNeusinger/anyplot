#' anyplot.ai
#' marimekko-basic: Basic Marimekko Chart
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens
THEME     <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG   <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK       <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT  <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
LABEL_LIGHT <- "#FFFDF6"  # near-white value text on dark fills (blue)
LABEL_DARK  <- "#1A1A17"  # dark value text on light and mid-tone fills (green, lavender, ochre)

# Imprint palette: all eight positions, one per product line in order
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
LABEL_MIN_HEIGHT <- 0.10  # segments shorter than this share of their column stay unlabeled
LABEL_MIN_WIDTH  <- 0.06  # columns narrower than this share of the grand total carry no labels
COLUMN_GAP       <- 0.016 # gap between neighbouring columns, as a share of the grand total
LIGHT_TEXT_BELOW <- 0.18  # fills with a relative luminance under this take light value text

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

# Width of every column is exactly its total; the gap is an offset that grows by one gap per column
grand_total <- sum(cols$total)
gap <- grand_total * COLUMN_GAP
cols <- cols |>
  mutate(offset = (row_number() - 1) * gap,
         xmin = xmin_raw + offset, xmax = xmax_raw + offset, xmid = (xmin + xmax) / 2,
         width_share = total / grand_total,
         axis_label = sub(" ", "\n", region))

# Value text: dark on light fills, near-white on dark fills, chosen by fill luminance
fill_colors <- setNames(IMPRINT_PALETTE[seq_along(products)], products)
fill_luminance <- apply(grDevices::col2rgb(fill_colors) / 255, 2, function(ch) {
  ch <- ifelse(ch <= 0.03928, ch / 12.92, ((ch + 0.055) / 1.055)^2.4)
  sum(ch * c(0.2126, 0.7152, 0.0722))
})
label_inks <- ifelse(fill_luminance < LIGHT_TEXT_BELOW, LABEL_LIGHT, LABEL_DARK)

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
    seg_height = ymax - ymin,
    label_ink  = label_inks[as.character(product)]
  ) |>
  ungroup()

plot_title <- "Technology Revenue Mix · marimekko-basic · r · ggplot2 · anyplot.ai"
title_fontsize <- max(8, round(12 * min(1, 67 / nchar(plot_title))))

p <- ggplot(tiles) +
  geom_rect(aes(xmin = xmin, xmax = xmax, ymin = ymin, ymax = ymax, fill = product),
            color = PAGE_BG, linewidth = 0.6) +
  geom_text(
    data = filter(tiles, seg_height >= LABEL_MIN_HEIGHT, width_share >= LABEL_MIN_WIDTH),
    aes(x = xmid, y = label_y, label = paste0("$", value, "M"), color = label_ink),
    size = 3.0, fontface = "bold"
  ) +
  scale_color_identity() +
  scale_x_continuous(
    breaks = cols$xmid, labels = cols$axis_label,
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
    axis.text.x       = element_text(color = INK_SOFT, size = 8.5, hjust = 0.5, vjust = 1, lineheight = 0.95),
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
