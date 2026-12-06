#' anyplot.ai
#' scatter-annotated: Annotated Scatter Plot with Text Labels
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(ragg)

# --- Theme tokens (Imprint palette) -------------------------------------------
THEME      <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG    <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK        <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT   <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED  <- if (THEME == "light") "#6B6A63" else "#A8A79F"
GRID       <- alpha(INK, 0.15)
GRID_MINOR <- alpha(INK, 0.05)
BRAND      <- "#009E73"  # Imprint palette position 1, the first series

# Columns: set these to your table's column names
RD_SPEND <- "R&D spending ($M)"    # role: x
REVENUE  <- "Annual revenue ($M)"  # role: y
COMPANY  <- "Company"              # role: label

# Data: replace this block with your own table, for example df <- read.csv("companies.csv", check.names = FALSE)
set.seed(42)
n_background <- 24
rd_bg <- runif(n_background, 8, 110)
rev_bg <- 2.8 * rd_bg + 45 + rnorm(n_background, 0, 55)

df <- tibble::tibble(
  !!RD_SPEND := c(rd_bg, 95, 88, 15, 22, 60, 45, 105, 30),
  !!REVENUE  := c(rev_bg, 340, 310, 120, 35, 240, 220, 200, 95),
  !!COMPANY  := c(
    rep(NA_character_, n_background),
    "Nimbus Systems", "Solace AI", "Cascade Software", "Fenwick Labs",
    "Vertex Robotics", "Quanta Devices", "Orbital Dynamics", "BrightWave Energy"
  )
)

# Plot: reads only df and the constants above
df <- df |> mutate(is_named = !is.na(.data[[COMPANY]]))
named <- df |> filter(is_named)
# Label offsets (data units), one per labeled point in table order, chosen so labels clear each other
SHIFT_X <- c(-9, 8, 10, 7, 8, -9, -11, 7)[seq_len(nrow(named))]
SHIFT_Y <- c(20, -22, 40, 16, 14, 18, -14, -16)[seq_len(nrow(named))]
named <- named |> mutate(shift_x = SHIFT_X, shift_y = SHIFT_Y)

p <- ggplot(df, aes(x = .data[[RD_SPEND]], y = .data[[REVENUE]])) +
  geom_segment(
    data = named,
    aes(xend = .data[[RD_SPEND]] + shift_x * 0.7,
        yend = .data[[REVENUE]] + shift_y * 0.7),
    color = INK_MUTED, linewidth = 0.3
  ) +
  geom_point(aes(size = is_named), color = BRAND, alpha = 0.7) +
  geom_text(
    data = named,
    aes(x = .data[[RD_SPEND]] + shift_x,
        y = .data[[REVENUE]] + shift_y,
        label = .data[[COMPANY]],
        hjust = ifelse(shift_x > 0, 0, 1)),
    color = INK, size = 3.9
  ) +
  scale_size_manual(values = c(`FALSE` = 2.5, `TRUE` = 3.5), guide = "none") +
  scale_x_continuous(expand = expansion(mult = c(0.06, 0.1))) +
  labs(x = RD_SPEND, y = REVENUE,
       title = "R&D Spending vs. Revenue · scatter-annotated · r · ggplot2 · anyplot.ai") +
  theme_minimal(base_size = 8) +
  theme(
    plot.background  = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major = element_line(color = GRID, linewidth = 0.3),
    panel.grid.minor = element_line(color = GRID_MINOR, linewidth = 0.2),
    axis.title       = element_text(color = INK, size = 10),
    axis.text        = element_text(color = INK_SOFT, size = 8),
    axis.ticks       = element_blank(),
    plot.title       = element_text(color = INK, size = 12),
    plot.margin      = margin(12, 16, 12, 12)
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
