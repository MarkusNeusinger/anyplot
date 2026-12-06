#' anyplot.ai
#' donut-basic: Basic Donut Chart
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint palette
IMPRINT_PALETTE <- c(
  "#009E73",  # 1 — brand green
  "#C475FD",  # 2 — lavender
  "#4467A3",  # 3 — blue
  "#BD8233",  # 4 — ochre
  "#AE3030",  # 5 — matte red
  "#2ABCCD",  # 6 — cyan
  "#954477",  # 7 — rose
  "#99B314"   # 8 — lime
)

# Columns: set these to your table's column names
CATEGORY <- "Department"          # role: category
VALUE    <- "Budget (million USD)"  # role: value

# Data: replace this block with your own table, for example df <- read.csv("budget.csv", check.names = FALSE)
set.seed(42)
df <- tibble::tibble(
  !!CATEGORY := c("Technology", "Operations", "Marketing", "Finance", "HR", "R&D"),
  !!VALUE    := c(2.8, 2.2, 1.9, 1.3, 1.1, 0.7)
)

# Plot: reads only df and the constants above
df <- df |>
  mutate(
    !!CATEGORY := factor(.data[[CATEGORY]], levels = unique(.data[[CATEGORY]])),
    pct         = .data[[VALUE]] / sum(.data[[VALUE]]),
    label       = paste0(sprintf("%.0f", pct * 100), "%")
  )

# geom_col stacks in reverse factor level order (last level first at y = 0).
# Compute midpoints in the same reverse order so labels land in their segments.
df_label <- df |>
  arrange(desc(as.integer(.data[[CATEGORY]]))) |>
  mutate(
    ymax = cumsum(pct),
    ymin = lag(ymax, default = 0),
    ymid = (ymax + ymin) / 2,
    fill_hex = IMPRINT_PALETTE[as.integer(.data[[CATEGORY]])],
    # relative luminance of the fill; dark text on light fills, white on dark ones
    lum = apply(grDevices::col2rgb(fill_hex) / 255, 2, \(ch) {
      ch <- ifelse(ch <= 0.03928, ch / 12.92, ((ch + 0.055) / 1.055)^2.4)
      sum(ch * c(0.2126, 0.7152, 0.0722))
    }),
    label_color = ifelse(lum > 0.18, "#1A1A17", "#FFFFFF")
  )

total_label <- paste0("$", sprintf("%.1f", sum(df[[VALUE]])), "M\nTotal Budget")

p <- ggplot(df) +
  geom_col(
    aes(x = 2, y = pct, fill = .data[[CATEGORY]]),
    width     = 1,
    color     = PAGE_BG,
    linewidth = 0.6
  ) +
  geom_text(
    data     = df_label,
    aes(x = 2, y = ymid, label = label, color = label_color),
    size     = 3.5,
    fontface = "bold"
  ) +
  annotate(
    "text",
    x          = 0,
    y          = 0,
    label      = total_label,
    color      = INK,
    size       = 5,
    fontface   = "bold",
    hjust      = 0.5,
    vjust      = 0.5,
    lineheight = 1.3
  ) +
  coord_polar(theta = "y", start = 0) +
  scale_x_continuous(limits = c(-0.5, 2.5), expand = c(0, 0)) +
  scale_fill_manual(values = rep_len(IMPRINT_PALETTE, nlevels(df[[CATEGORY]]))) +
  scale_color_identity() +
  labs(
    title = "donut-basic · r · ggplot2 · anyplot.ai",
    fill  = CATEGORY
  ) +
  theme_void() +
  theme(
    plot.background     = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background    = element_rect(fill = PAGE_BG, color = NA),
    plot.title          = element_text(
      color  = INK,
      size   = 12,
      hjust  = 0.5,
      margin = margin(b = 10)
    ),
    plot.title.position = "plot",
    legend.position     = "right",
    legend.text         = element_text(color = INK_SOFT, size = 8),
    legend.title        = element_text(color = INK, size = 10),
    legend.background   = element_rect(fill = ELEVATED_BG, color = NA),
    legend.key.size     = unit(14, "pt"),
    plot.margin         = margin(20, 20, 20, 20)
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
