#' anyplot.ai
#' pie-basic: Basic Pie Chart
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-05-28

library(ggplot2)
library(dplyr)
library(ragg)

THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint palette
IMPRINT_PALETTE <- c(
  "#009E73", "#C475FD", "#4467A3", "#BD8233",
  "#AE3030", "#2ABCCD", "#954477", "#99B314"
)

# Columns: set these to your table's column names
DEPARTMENT <- "Department"                 # role: category
BUDGET     <- "Budget (million USD)"       # role: value

# Data: replace this block with your own table, for example df <- read.csv("budget.csv", check.names = FALSE)
df <- tibble::tibble(
  !!DEPARTMENT := c("R&D", "Marketing", "Operations", "Sales", "HR", "IT"),
  !!BUDGET     := c(32, 22, 18, 14, 10, 4)
)

# Plot: reads only df and the constants above
df <- df |>
  filter(!is.na(.data[[BUDGET]])) |>
  arrange(desc(.data[[BUDGET]])) |>
  mutate(
    !!DEPARTMENT := factor(.data[[DEPARTMENT]], levels = .data[[DEPARTMENT]]),
    share        = .data[[BUDGET]] / sum(.data[[BUDGET]]),
    theta_end    = 2 * pi * cumsum(share),
    theta_start  = theta_end - 2 * pi * share,
    theta_mid    = (theta_start + theta_end) / 2,
    # the largest slice is pulled out along its bisector; its radius stays 1
    pull         = if_else(.data[[BUDGET]] == max(.data[[BUDGET]]), 0.1, 0),
    narrow       = share < 0.06,
    label        = sprintf("%.0f%%", share * 100),
    label_r      = if_else(narrow, 1.14, 0.62)
  )

# Slice outlines as polygons on a Cartesian plane (clockwise from 12 o'clock),
# so a pulled-out slice moves as a whole and the circle stays undistorted.
ARC_POINTS <- 120
slices <- df |>
  group_by(.data[[DEPARTMENT]]) |>
  reframe(
    arc = list(seq(theta_start, theta_end, length.out = ARC_POINTS)),
    x   = c(0, sin(arc[[1]])) + pull * sin(theta_mid),
    y   = c(0, cos(arc[[1]])) + pull * cos(theta_mid)
  ) |>
  select(-arc)

df <- df |>
  mutate(
    lx = label_r * sin(theta_mid) + pull * sin(theta_mid),
    ly = label_r * cos(theta_mid) + pull * cos(theta_mid)
  )

LIMIT <- max(1 + df$pull, df$label_r) + 0.12

p <- ggplot() +
  geom_polygon(
    data = slices,
    aes(x = x, y = y, group = .data[[DEPARTMENT]], fill = .data[[DEPARTMENT]]),
    color     = PAGE_BG,
    linewidth = 0.8
  ) +
  geom_text(
    data = filter(df, !narrow),
    aes(x = lx, y = ly, label = label),
    color    = "#FAF8F1",
    size     = 5,
    fontface = "bold"
  ) +
  geom_text(
    data = filter(df, narrow),
    aes(x = lx, y = ly, label = label),
    color    = INK,
    size     = 5,
    fontface = "bold"
  ) +
  coord_fixed(xlim = c(-LIMIT, LIMIT), ylim = c(-LIMIT, LIMIT), expand = FALSE) +
  scale_fill_manual(values = rep_len(IMPRINT_PALETTE, nlevels(df[[DEPARTMENT]]))) +
  labs(
    title = "pie-basic · r · ggplot2 · anyplot.ai",
    fill  = DEPARTMENT
  ) +
  theme_void() +
  theme(
    plot.background     = element_rect(fill = PAGE_BG, color = PAGE_BG),
    plot.title          = element_text(
      color  = INK,
      size   = 12,
      hjust  = 0.5,
      face   = "bold",
      margin = margin(b = 4, t = 8)
    ),
    plot.title.position = "plot",
    legend.position     = "bottom",
    legend.text         = element_text(color = INK_SOFT, size = 8),
    legend.title        = element_text(color = INK, size = 10),
    legend.background   = element_rect(fill = ELEVATED_BG, color = INK_SOFT, linewidth = 0.5),
    legend.key.size     = unit(0.5, "cm"),
    legend.margin       = margin(6, 8, 6, 8),
    plot.margin         = margin(8, 12, 12, 12)
  )

ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)
