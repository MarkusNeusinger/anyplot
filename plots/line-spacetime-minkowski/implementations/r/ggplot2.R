#' anyplot.ai
#' line-spacetime-minkowski: Spacetime Diagram with Light Cone and Moving Observer (Minkowski Diagram)
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Created: 2026-12-25

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"
GRID        <- alpha(INK, 0.10)

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
BETA          <- 0.6                    # speed of the moving observer, v / c
OBSERVER      <- IMPRINT_PALETTE[1]     # tilted axes and everything parallel to them
EVENT_COLOR   <- IMPRINT_PALETTE[2]
LIGHT_COLOR   <- IMPRINT_PALETTE[4]
OTHER_COLORS  <- IMPRINT_PALETTE[-c(1, 2, 4)]
CONE_FILL     <- alpha(INK_MUTED, 0.12)
KIND_PATH     <- "worldline"            # the two kinds the spec defines
KIND_EVENT    <- "event"
GAMMA         <- 1 / sqrt(1 - BETA^2)
to_xp  <- function(x, ct) GAMMA * (x - BETA * ct)
to_ctp <- function(x, ct) GAMMA * (ct - BETA * x)
fmt    <- function(v) gsub("-", "−", format(round(v, 2), drop0trailing = TRUE, trim = TRUE))

# Columns: set these to your table's column names
OBJECT <- "object"                     # role: object
KIND   <- "kind"                       # role: kind
STEP   <- "step"                       # role: step
POS    <- "Position x (light-years)"   # role: x
TIME   <- "Time ct (light-years)"      # role: ct

# Data: replace this block with your own table, for example df <- read.csv("spacetime.csv", check.names = FALSE)
# Earth and a star 6 light-years away at rest; the star explodes as a supernova at ct = 4.
# A spaceship leaves Earth at 0.6 c; two flashes, A and B, are simultaneous for the ship, not for Earth
ct_path <- c(-2.5, 3.5, 9.5)
df <- tibble::tibble(
  !!OBJECT := c(rep("Spaceship", 3), rep("Star", 3), rep("Earth", 3),
                "Flash A", "Flash B", "Supernova"),
  !!KIND   := c(rep(KIND_PATH, 9), rep(KIND_EVENT, 3)),
  !!STEP   := c(1:3, 1:3, 1:3, 1, 1, 1),
  !!POS    := c(BETA * ct_path, rep(6, 3), rep(0, 3), -1, 4, 6),
  !!TIME   := c(ct_path, c(-2.5, 0.75, 4), ct_path, 2.4, 5.4, 4)
)

# Plot: reads only df and the constants above
df <- df |>
  filter(!is.na(.data[[POS]]), !is.na(.data[[TIME]])) |>
  mutate(across(all_of(OBJECT), \(v) factor(v, levels = unique(v)))) |>
  arrange(.data[[OBJECT]], .data[[STEP]])
worldlines <- df |> filter(.data[[KIND]] == KIND_PATH)
events     <- df |> filter(.data[[KIND]] == KIND_EVENT) |>
  mutate(xp = to_xp(.data[[POS]], .data[[TIME]]), ctp = to_ctp(.data[[POS]], .data[[TIME]]))

# Square plot window around the data and the origin, the same span on both axes
pad   <- 0.08 * max(diff(range(c(df[[POS]], 0))), diff(range(c(df[[TIME]], 0))))
x_lim <- range(c(df[[POS]], 0)) + c(-1, 1) * pad
y_lim <- range(c(df[[TIME]], 0)) + c(-1, 1) * pad
span  <- max(diff(x_lim), diff(y_lim))
x_lim <- mean(x_lim) + c(-0.5, 0.5) * span
y_lim <- mean(y_lim) + c(-0.5, 0.5) * span
far   <- 4 * span
breaks <- scales::breaks_pretty(n = 8)(c(x_lim, y_lim))
step  <- diff(breaks)[1]
unit  <- 0.012 * span

# The moving observer: the worldline that runs along x = beta * ct
observer_name <- worldlines |>
  group_by(.data[[OBJECT]]) |>
  summarise(on_axis = all(abs(.data[[POS]] - BETA * .data[[TIME]]) < 1e-6 * span)) |>
  filter(on_axis) |>
  pull(1) |>
  as.character()
other_names <- setdiff(levels(df[[OBJECT]]), c(observer_name, as.character(events[[OBJECT]])))
line_colors <- c(setNames(rep(OBSERVER, length(observer_name)), observer_name),
                 setNames(OTHER_COLORS[seq_along(other_names)], other_names))

# Light cone regions and lines
cone <- tibble::tibble(x = c(0, far, -far, 0, far, -far),
                       y = c(0, far, far, 0, -far, -far),
                       part = rep(c("future", "past"), each = 3))
light <- tibble::tibble(slope = c(1, -1), intercept = 0)

# Tilted axes, their ticks (spaced by the Lorentz unit stretch) and labels
tilted <- tibble::tibble(slope = c(BETA, 1 / BETA), intercept = 0)
tick_vals <- seq(-10, 10) * step
tick_vals <- tick_vals[tick_vals != 0]
ticks <- bind_rows(
  tibble::tibble(axis = "x'", v = tick_vals, x = GAMMA * tick_vals, y = GAMMA * BETA * tick_vals),
  tibble::tibble(axis = "ct'", v = tick_vals, x = GAMMA * BETA * tick_vals, y = GAMMA * tick_vals)
) |>
  filter(x > x_lim[1] + 2 * unit, x < x_lim[2] - 8 * unit, y > y_lim[1] + 2 * unit, y < y_lim[2] - 8 * unit) |>
  mutate(dx = if_else(axis == "x'", BETA, 1) / sqrt(1 + BETA^2) * unit * 1.4,
         dy = if_else(axis == "x'", -1, -BETA) / sqrt(1 + BETA^2) * unit * 1.4,
         # a number that would sit on a light line goes to the other side of its axis
         flip = if_else(abs(abs(x + 2.6 * dx) - abs(y + 2.6 * dy)) / sqrt(2) < 3 * unit, -1, 1))
x_end_t  <- min(x_lim[2], y_lim[2] / BETA) - 3 * unit
ct_end_t <- min(y_lim[2], x_lim[2] / BETA) - 3 * unit
axis_names <- tibble::tibble(
  x = c(x_end_t, BETA * ct_end_t + 2.2 * unit),
  y = c(BETA * x_end_t + 3.2 * unit, ct_end_t),
  label = c("x′", "ct′"), hjust = c(1, 0)
)

# Events simultaneous for the moving observer share one line parallel to the x' axis
simul <- events |>
  mutate(group_ct = round(ctp, 6)) |>
  group_by(group_ct) |>
  filter(n() > 1) |>
  summarise(ctp = first(ctp), .groups = "drop")
simul_lines <- simul |>
  mutate(slope = BETA, intercept = ctp / GAMMA)   # the line ct = beta x + ct' / gamma
simul_labels <- simul |>
  mutate(x = 3 * unit,                  # between the upright ct axis and the ct' axis, clear of the light lines
         y = GAMMA * ctp + BETA * (3 * unit - GAMMA * BETA * ctp) + 1.5 * unit,
         label = paste0("simultaneous\nct′ = ", fmt(ctp)))

# Dashed projections onto the tilted axes for the events off every axis and off a simultaneity line
off_axes <- events |>
  filter(abs(.data[[POS]]) > 1e-6, abs(.data[[TIME]]) > 1e-6, abs(xp) > 1e-6, abs(ctp) > 1e-6)
projected <- off_axes |> filter(!(round(ctp, 6) %in% simul$group_ct))
if (nrow(projected) == 0) projected <- head(off_axes, 1)
proj <- bind_rows(
  projected |> transmute(x = .data[[POS]], y = .data[[TIME]], xend = GAMMA * BETA * ctp, yend = GAMMA * ctp),
  projected |> transmute(x = .data[[POS]], y = .data[[TIME]], xend = GAMMA * xp, yend = GAMMA * BETA * xp)
)
proj_ends <- proj |> transmute(x = xend, y = yend)

# Event labels sit beside their points, each clear of the lines; Flash B gets a leader
placement <- tibble::tibble(
  name = c("Flash A", "Flash B", "Supernova"),
  ox = c(0.75, -1, 0.3), oy = c(0.6, 0.2, -0.5),
  hjust = c(1, 1, 0), vjust = c(0, 0, 1), leader = c(FALSE, TRUE, FALSE)
)
event_labels <- events |>
  mutate(name = as.character(.data[[OBJECT]]),
         label = paste0(name,
                        "\n(x, ct) = (", fmt(.data[[POS]]), ", ", fmt(.data[[TIME]]), ")",
                        "\n(x′, ct′) = (", fmt(xp), ", ", fmt(ctp), ")")) |>
  left_join(placement, by = "name") |>
  mutate(ox = coalesce(ox, 2.5 * unit), oy = coalesce(oy, 0), hjust = coalesce(hjust, 0),
         vjust = coalesce(vjust, 0.5), leader = coalesce(leader, FALSE),
         lx = .data[[POS]] + ox, ly = .data[[TIME]] + oy)
leaders <- event_labels |> filter(leader) |>
  transmute(x = .data[[POS]], y = .data[[TIME]], xend = lx + 0.1, yend = ly + 0.35)

wl_labels <- worldlines |>
  group_by(.data[[OBJECT]]) |>
  mutate(at_foot = isTRUE(n_distinct(.data[[POS]]) == 1 && any(.data[[POS]] %in% events[[POS]]))) |>
  slice(if (isTRUE(first(at_foot)))which.min(.data[[STEP]]) else which.max(.data[[STEP]])) |>
  ungroup() |>
  mutate(name = as.character(.data[[OBJECT]]),
         is_observer = name %in% observer_name,
         label = if_else(is_observer, paste0(name, ", v = ", fmt(BETA), "c"), name),
         to_left = .data[[POS]] <= BETA * .data[[TIME]] + 1e-6 * span,
         lx = .data[[POS]] + if_else(to_left, -1.5, 1.5) * unit,
         hjust = if_else(to_left, 1, 0),
         y = if_else(at_foot, .data[[TIME]] + 2 * unit, pmin(.data[[TIME]], y_lim[2] - 3 * unit)),
         vjust = if_else(at_foot, 0, 1))

region_labels <- tibble::tibble(
  x = c(0.5 * x_lim[1], 0.1 * span, x_lim[1] + 2 * unit, x_lim[2] - 2 * unit),
  y = c(y_lim[2] - 12 * unit, y_lim[1] + 5 * unit, -0.035 * span, 0.06 * span),
  label = c("FUTURE", "PAST", "ELSEWHERE", "ELSEWHERE"),
  hjust = c(0.5, 0, 0, 1)
)
light_label <- tibble::tibble(x = 0.04 * span, y = -0.04 * span + 1.5 * unit,
                              label = "light ray, x = −ct")

title <- "line-spacetime-minkowski · r · ggplot2 · anyplot.ai"
title_size <- max(8, round(12 * min(1, 67 / nchar(title))))

p <- ggplot() +
  geom_polygon(data = cone, aes(x = x, y = y, group = part), fill = CONE_FILL, color = NA) +
  geom_hline(yintercept = 0, color = INK, linewidth = 0.45) +
  geom_vline(xintercept = 0, color = INK, linewidth = 0.45) +
  geom_abline(data = light, aes(slope = slope, intercept = intercept),
              color = LIGHT_COLOR, linewidth = 0.8) +
  geom_abline(data = tilted, aes(slope = slope, intercept = intercept),
              color = OBSERVER, linewidth = 0.45) +
  geom_segment(data = ticks, aes(x = x - dx, y = y - dy, xend = x + dx, yend = y + dy),
               color = OBSERVER, linewidth = 0.45) +
  geom_text(data = ticks, aes(x = x + 2.6 * flip * dx, y = y + 2.6 * flip * dy, label = fmt(v)),
            color = OBSERVER, size = 2.6, fontface = "bold") +
  geom_abline(data = simul_lines, aes(slope = slope, intercept = intercept),
              color = OBSERVER, linewidth = 0.55) +
  geom_text(data = simul_labels, aes(x = x, y = y, label = label), color = OBSERVER,
            size = 2.6, hjust = 0, vjust = 0, lineheight = 0.9, angle = atan(BETA) * 180 / pi) +
  geom_segment(data = proj, aes(x = x, y = y, xend = xend, yend = yend),
               color = OBSERVER, linewidth = 0.5, linetype = "22") +
  geom_point(data = proj_ends, aes(x = x, y = y), color = OBSERVER, size = 1.4) +
  geom_path(data = worldlines,
            aes(x = .data[[POS]], y = .data[[TIME]], group = .data[[OBJECT]], color = .data[[OBJECT]]),
            linewidth = 1.6, lineend = "round") +
  geom_point(data = events, aes(x = .data[[POS]], y = .data[[TIME]]),
             shape = 21, fill = EVENT_COLOR, color = INK, size = 3.2, stroke = 0.5) +
  geom_segment(data = leaders, aes(x = x, y = y, xend = xend, yend = yend),
               color = INK_MUTED, linewidth = 0.3) +
  geom_text(data = event_labels, aes(x = lx, y = ly, label = label, hjust = hjust, vjust = vjust),
            size = 2.4, color = INK, lineheight = 0.95) +
  geom_text(data = wl_labels, aes(x = lx, y = y, label = label, hjust = hjust, vjust = vjust, color = .data[[OBJECT]]),
            size = 2.9, fontface = "bold") +
  geom_text(data = axis_names, aes(x = x, y = y, label = label, hjust = hjust),
            color = OBSERVER, size = 4.2, fontface = "bold") +
  geom_text(data = region_labels, aes(x = x, y = y, label = label, hjust = hjust),
            color = INK_MUTED, size = 3.2, fontface = "bold") +
  geom_text(data = light_label, aes(x = x, y = y, label = label), color = LIGHT_COLOR,
            size = 2.8, fontface = "bold", angle = -45, hjust = 0, vjust = 0) +
  scale_color_manual(values = line_colors, guide = "none") +
  scale_x_continuous(breaks = breaks) +
  scale_y_continuous(breaks = breaks) +
  coord_fixed(ratio = 1, xlim = x_lim, ylim = y_lim, expand = FALSE) +
  labs(title = title, x = POS, y = TIME) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background  = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major = element_line(color = GRID, linewidth = 0.3),
    panel.grid.minor = element_blank(),
    axis.title       = element_text(color = INK, size = 10),
    axis.text        = element_text(color = INK_SOFT, size = 8),
    plot.title       = element_text(color = INK, size = title_size, face = "bold", hjust = 0.5),
    plot.margin      = margin(12, 14, 10, 10)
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
