#' anyplot.ai
#' subplot-mosaic: Mosaic Subplot Layout with Varying Sizes
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-09-09

library(ggplot2)
library(patchwork)
library(ragg)

# --- Theme tokens ------------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")
BRAND <- IMPRINT_PALETTE[1]

# Constants
DAY_ZERO <- as.Date("2024-05-31")  # day 1 is June 1, 2024

# Columns: set these to your table's column names
PANEL     <- "Panel"                # role: extra
DAY       <- "Day"                  # role: x
SESSION   <- "Avg session (s)"      # role: extra
GROUP     <- "Device or page"       # role: extra
VALUE     <- "Value"                # role: y
PAGEVIEWS <- "Pageviews"            # role: z

# Data: replace this block with your own table, for example df <- read.csv("panels.csv", check.names = FALSE)
# Website analytics dashboard, one row per mark; the Panel column picks the cell
set.seed(42)
page_views <- pmax(500, round(3000 + cumsum(rnorm(30, mean = 10, sd = 120))))
device_visits <- c(12500, 8700, 2100)
avg_session_sec <- c(145, 210, 95, 130, 260, 175) + rnorm(6, 0, 10)
bounce_rate_pct <- c(38, 22, 55, 47, 18, 33) + rnorm(6, 0, 3)
bounce_trend <- pmax(10, 45 - seq(0, 13) * 0.6 + rnorm(14, 0, 2))
session_trend <- 150 + seq(0, 13) * 3 + rnorm(14, 0, 8)
conversion_trend <- pmax(0, 2.1 + seq(0, 13) * 0.05 + rnorm(14, 0, 0.15))
df <- tibble::tibble(
  !!PANEL     := c(rep("Daily page views", 30), rep("Traffic by device", 3),
                   rep("Page engagement", 6), rep("Bounce rate (%)", 14),
                   rep("Avg session (s)", 14), rep("Conversion rate (%)", 14)),
  !!DAY       := c(1:30, rep(NA, 3), rep(NA, 6), rep(17:30, 3)),
  !!SESSION   := c(rep(NA, 33), avg_session_sec, rep(NA, 42)),
  !!GROUP     := c(rep(NA, 30), c("Desktop", "Mobile", "Tablet"),
                   c("Home", "Blog", "Product", "Pricing", "Docs", "Support"),
                   rep(NA, 42)),
  !!VALUE     := c(page_views, device_visits, bounce_rate_pct,
                   bounce_trend, session_trend, conversion_trend),
  !!PAGEVIEWS := c(rep(NA, 33), c(9800, 4200, 3100, 2600, 2000, 1400), rep(NA, 42))
)

# Plot: reads only df and the constants above
panels <- split(df, factor(df[[PANEL]], levels = unique(df[[PANEL]])))
panels <- c(panels, rep(list(df[0, ]), max(0, 6 - length(panels))))  # a smaller table leaves the later cells empty
panel_titles <- c(names(panels), rep("", 6))
day_labels <- function(d) format(DAY_ZERO + d, "%b %d")

base_chrome <- theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.minor  = element_blank(),
    panel.grid.major  = element_line(color = GRID, linewidth = 0.3),
    axis.title        = element_text(color = INK),
    axis.text         = element_text(color = INK_SOFT),
    plot.title        = element_text(color = INK, face = "plain", size = 10, hjust = 0),
    legend.position   = "none",
    plot.margin       = margin(8, 8, 8, 8, unit = "pt")
  )

# --- Panel A: overview (wide, top row) ---------------------------------------
panel_a <- ggplot(panels[[1]], aes(.data[[DAY]], .data[[VALUE]])) +
  geom_area(fill = BRAND, alpha = 0.15) +
  geom_line(color = BRAND, linewidth = 1.1) +
  labs(title = panel_titles[1], x = NULL, y = "Views") +
  scale_x_continuous(labels = day_labels, expand = expansion(mult = 0.01)) +
  scale_y_continuous(labels = scales::comma, expand = expansion(mult = c(0, 0.06))) +
  base_chrome +
  theme(
    panel.grid.major.x = element_blank(),
    axis.title.y = element_text(size = 9), axis.text = element_text(size = 8)
  )

# --- Panel B: device breakdown (medium, spans 2 cols) -------------------------
panel_b <- ggplot(panels[[2]], aes(factor(.data[[GROUP]], levels = unique(.data[[GROUP]])), .data[[VALUE]])) +
  geom_col(fill = BRAND, width = 0.6) +
  geom_text(
    aes(label = scales::comma(.data[[VALUE]])), vjust = -0.4, size = 2.8, color = INK
  ) +
  labs(title = panel_titles[2], x = NULL, y = "Visits") +
  scale_y_continuous(labels = scales::comma, expand = expansion(mult = c(0, 0.3))) +
  coord_cartesian(clip = "off") +
  base_chrome +
  theme(
    panel.grid.major.x = element_blank(),
    axis.title.y = element_text(size = 9), axis.text = element_text(size = 8)
  )

# --- Panel C: page engagement (medium) ----------------------------------------
panel_c <- ggplot(panels[[3]], aes(.data[[SESSION]], .data[[VALUE]])) +
  geom_point(aes(size = .data[[PAGEVIEWS]]), color = BRAND, alpha = 0.75) +
  labs(title = panel_titles[3], x = SESSION, y = "Bounce (%)") +
  scale_size_area(
    name = PAGEVIEWS, max_size = 8,
    breaks = scales::breaks_extended(5), labels = scales::comma
  ) +
  scale_y_continuous(expand = expansion(mult = c(0.05, 0.15))) +
  coord_cartesian(clip = "off") +
  base_chrome +
  theme(
    axis.title          = element_text(size = 8.5),
    axis.text           = element_text(size = 8),
    legend.position     = "right",
    legend.background   = element_rect(fill = PAGE_BG, color = NA),
    legend.text         = element_text(size = 7.5, color = INK_SOFT),
    legend.title        = element_text(size = 8, color = INK),
    legend.key.size     = unit(9, "pt"),
    legend.margin       = margin(0, 0, 0, 0),
    legend.box.spacing  = unit(3, "pt")
  )

# --- Panels D/E/F: small metric trends (bottom row) ---------------------------
small_chrome <- base_chrome +
  theme(
    panel.grid.major.x = element_blank(),
    axis.title  = element_blank(),
    axis.text.y = element_text(size = 8),
    axis.text.x = element_text(size = 8),
    plot.title  = element_text(size = 9.5)
  )

small <- list()
for (i in 4:6) {
  small[[i - 3]] <- ggplot(panels[[i]], aes(.data[[DAY]], .data[[VALUE]])) +
    geom_line(color = BRAND, linewidth = 1.0) +
    geom_point(color = BRAND, size = 2.2) +
    labs(title = panel_titles[i]) +
    scale_x_continuous(labels = day_labels, n.breaks = 4) +
    scale_y_continuous(expand = expansion(mult = 0.15)) +
    small_chrome
}
panel_d <- small[[1]]
panel_e <- small[[2]]

peak <- panels[[6]][which.max(panels[[6]][[VALUE]]), ]
panel_f <- small[[3]] +
  geom_point(data = peak, color = BRAND, size = 3.6) +
  geom_text(
    data = peak, aes(label = sprintf("%.1f%%", .data[[VALUE]])),
    vjust = -1.1, size = 2.8, color = INK, fontface = "bold"
  ) +
  scale_y_continuous(expand = expansion(mult = c(0.15, 0.5))) +
  coord_cartesian(clip = "off")

# --- Mosaic assembly -----------------------------------------------------
# Layout string:  "AAA
#                  BBC
#                  DEF"
# patchwork::wrap_plots() composites full plot grobs (including each panel's
# own legend, and any coord_cartesian(clip = "off") overflow).
title_text <- "subplot-mosaic · r · ggplot2 · anyplot.ai"

mosaic <- wrap_plots(
  A = panel_a, B = panel_b, C = panel_c,
  D = panel_d, E = panel_e, F = panel_f,
  design = "AAA\nBBC\nDEF",
  heights = c(1.8, 1.3, 1)
) +
  plot_annotation(
    title = title_text,
    theme = theme(
      plot.title      = element_text(size = 12, face = "bold", color = INK, hjust = 0),
      plot.background = element_rect(fill = PAGE_BG, color = PAGE_BG)
    )
  )

# --- Save ----------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = mosaic,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400,
  bg       = PAGE_BG
)
