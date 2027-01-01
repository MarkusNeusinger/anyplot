#' anyplot.ai
#' line-parametric: Parametric Curve Plot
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
  !!CURVE   := rep(c("Lissajous (3:2), t = 0 to 2π", "Archimedean Spiral, t = 0 to 4π"), each = n)
)

# Plot: reads only df and the constants above
df <- df |>
  mutate(!!CURVE := factor(.data[[CURVE]], levels = unique(.data[[CURVE]]))) |>
  group_by(.data[[CURVE]]) |>
  arrange(.data[[T_PARAM]], .by_group = TRUE) |>
  mutate(t_norm = (.data[[T_PARAM]] - min(.data[[T_PARAM]])) /
                   (max(.data[[T_PARAM]]) - min(.data[[T_PARAM]]))) |>
  ungroup()

END_ROLE <- "Endpoint"
START_LAB <- "start (t = 0)"
END_LAB   <- "end (t = max)"
endpoints <- bind_rows(
  df |> group_by(.data[[CURVE]]) |> slice_min(.data[[T_PARAM]], n = 1, with_ties = FALSE) |> ungroup() |> mutate(!!END_ROLE := START_LAB),
  df |> group_by(.data[[CURVE]]) |> slice_max(.data[[T_PARAM]], n = 1, with_ties = FALSE) |> ungroup() |> mutate(!!END_ROLE := END_LAB)
) |>
  mutate(!!END_ROLE := factor(.data[[END_ROLE]], levels = c(START_LAB, END_LAB)))

# Square view window per panel: the same span on x and y around the curve's center,
# so one unit has the same length on both axes in every panel (free scales + aspect.ratio = 1)
view_box <- df |>
  group_by(.data[[CURVE]]) |>
  summarise(
    cx   = mean(range(.data[[X_COORD]])),
    cy   = mean(range(.data[[Y_COORD]])),
    half = 0.53 * max(diff(range(.data[[X_COORD]])), diff(range(.data[[Y_COORD]]))),
    .groups = "drop"
  )
view_box <- bind_rows(
  view_box |> mutate(vx = cx - half, vy = cy - half),
  view_box |> mutate(vx = cx + half, vy = cy + half)
)

p <- ggplot(df, aes(x = .data[[X_COORD]], y = .data[[Y_COORD]])) +
  geom_blank(data = view_box, aes(x = vx, y = vy)) +
  geom_path(aes(color = t_norm), linewidth = 1.0) +
  geom_point(
    data = endpoints,
    aes(x = .data[[X_COORD]], y = .data[[Y_COORD]],
        fill = .data[[END_ROLE]], shape = .data[[END_ROLE]]),
    color = PAGE_BG,
    size  = 3.8,
    stroke = 0.6
  ) +
  scale_fill_manual(values = IMPRINT_PALETTE) +
  scale_shape_manual(values = setNames(c(21, 22), c(START_LAB, END_LAB))) +
  scale_color_gradientn(
    colours = SEQ_MARKS$colours,
    values  = SEQ_MARKS$values,
    name    = T_PARAM,
    breaks  = c(0, 1),
    labels  = c("start", "end"),
    guide   = guide_colourbar(ticks = FALSE, order = 1)
  ) +
  guides(
    fill  = guide_legend(order = 2),
    shape = guide_legend(order = 2)
  ) +
  facet_wrap(vars(.data[[CURVE]]), scales = "free") +
  labs(
    title   = "line-parametric · r · ggplot2 · anyplot.ai",
    x       = X_COORD,
    y       = Y_COORD,
    fill    = NULL,
    shape   = NULL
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
    legend.background = element_rect(fill = ELEVATED_BG, color = INK_SOFT,
                                      linewidth = 0.3),
    legend.margin     = margin(10, 10, 10, 10),
    legend.spacing.y  = unit(0.4, "cm"),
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
