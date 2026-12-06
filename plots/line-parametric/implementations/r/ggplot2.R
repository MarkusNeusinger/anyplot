#' anyplot.ai
#' line-parametric: Parametric Curve Plot
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-06-20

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
IMPRINT_PALETTE <- c(
  "#009E73",  # 1 — brand green (first series)
  "#C475FD",  # 2 — lavender
  "#4467A3",  # 3 — blue
  "#BD8233",  # 4 — ochre
  "#AE3030",  # 5 — matte red
  "#2ABCCD",  # 6 — cyan
  "#954477",  # 7 — rose
  "#99B314"   # 8 — lime
)

# Imprint sequential ramp for marks (colored lines on the page)
SEQ_MARKS <- if (THEME == "light") {
  list(colours = c("#009E73", "#024582", "#351E45"), values = c(0, 0.687, 1))
} else {
  list(colours = c("#6F7E20", "#009E73", "#CDD9FF"), values = c(0, 0.21, 1))
}

# Columns: set these to your table's column names
T_PARAM <- "t"      # role: t
X_COORD <- "x(t)"   # role: x
Y_COORD <- "y(t)"   # role: y
CURVE   <- "Curve"  # role: extra

# Data: replace this block with your own table, for example df <- read.csv("curves.csv", check.names = FALSE)
n <- 1200
t_liss <- seq(0, 2 * pi, length.out = n)
t_sprl <- seq(0, 4 * pi, length.out = n)
df <- tibble::tibble(
  !!T_PARAM := c(t_liss, t_sprl),
  !!X_COORD := c(sin(3 * t_liss), t_sprl * cos(t_sprl)),
  !!Y_COORD := c(sin(2 * t_liss), t_sprl * sin(t_sprl)),
  !!CURVE   := rep(c("Lissajous (3:2)", "Archimedean Spiral"), each = n)
)

# Plot: reads only df and the constants above
df <- df |>
  mutate(!!CURVE := factor(.data[[CURVE]], levels = unique(.data[[CURVE]]))) |>
  group_by(.data[[CURVE]]) |>
  arrange(.data[[T_PARAM]], .by_group = TRUE) |>
  mutate(t_norm = (.data[[T_PARAM]] - min(.data[[T_PARAM]])) /
                   (max(.data[[T_PARAM]]) - min(.data[[T_PARAM]]))) |>
  ungroup()

start_pts <- df |> group_by(.data[[CURVE]]) |> slice_min(.data[[T_PARAM]], n = 1) |> ungroup()
end_pts   <- df |> group_by(.data[[CURVE]]) |> slice_max(.data[[T_PARAM]], n = 1) |> ungroup()

p <- ggplot(df, aes(x = .data[[X_COORD]], y = .data[[Y_COORD]], color = t_norm)) +
  geom_path(linewidth = 1.0) +
  geom_point(
    data = start_pts,
    inherit.aes = FALSE,
    aes(x = .data[[X_COORD]], y = .data[[Y_COORD]]),
    color = IMPRINT_PALETTE[1],
    size  = 3.5,
    shape = 19
  ) +
  geom_point(
    data = end_pts,
    inherit.aes = FALSE,
    aes(x = .data[[X_COORD]], y = .data[[Y_COORD]]),
    color = IMPRINT_PALETTE[3],
    size  = 3.5,
    shape = 15
  ) +
  scale_color_gradientn(
    colours = SEQ_MARKS$colours,
    values  = SEQ_MARKS$values,
    name    = "t (0 to 1)"
  ) +
  facet_wrap(vars(.data[[CURVE]]), scales = "free") +
  labs(
    title   = "line-parametric · r · ggplot2 · anyplot.ai",
    x       = X_COORD,
    y       = Y_COORD,
    caption = "● start (t = 0)    ■ end (t = max)"
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background  = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major = element_line(color = GRID, linewidth = 0.3),
    panel.grid.minor  = element_blank(),
    panel.border      = element_blank(),
    axis.title        = element_text(color = INK,      size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    axis.line         = element_line(color = INK_SOFT, linewidth = 0.4),
    plot.title        = element_text(color = INK,      size = 12,
                                     margin = margin(b = 10)),
    plot.caption      = element_text(color = INK_SOFT, size = 8,
                                     hjust = 0, margin = margin(t = 8)),
    legend.background = element_rect(fill = ELEVATED_BG, color = INK_SOFT,
                                      linewidth = 0.3),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.title      = element_text(color = INK,      size = 10),
    legend.key.width  = unit(1.2, "cm"),
    strip.text        = element_text(color = INK, size = 10, face = "bold",
                                     margin = margin(b = 6)),
    strip.background  = element_blank(),
    aspect.ratio      = 1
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
