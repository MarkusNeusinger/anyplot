#' anyplot.ai
#' windbarb-basic: Wind Barb Plot for Meteorological Data
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(ragg)

# Theme tokens
THEME     <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG   <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK       <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT  <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID      <- alpha(INK, 0.15)
# Imprint palette: position 1 is the only series
BARB_COLOR <- "#009E73"

# Columns: set these to your table's column names
LON  <- "Longitude (deg)"       # role: x
LAT  <- "Latitude (deg)"        # role: y
U_KT <- "Zonal wind u (kt)"     # role: u
V_KT <- "Meridional wind v (kt)" # role: v

# Data: replace this block with your own table, for example df <- read.csv("winds.csv", check.names = FALSE)
# A 9x7 grid of surface stations around a simulated Northern Hemisphere cyclone
# (Rankine vortex, counterclockwise, 15 % inflow).
set.seed(42)
grid <- expand.grid(lon = seq(-82, -56, length.out = 9), lat = seq(32, 48, length.out = 7))
dx   <- grid$lon + 69
dy   <- grid$lat - 40
r    <- sqrt(dx^2 + dy^2)
speed <- ifelse(r < 6, 62 * r / 6, 62 * 6 / pmax(r, 0.01))
flow_x <- -dy / pmax(r, 0.01) * 0.85 - dx / pmax(r, 0.01) * 0.15
flow_y <-  dx / pmax(r, 0.01) * 0.85 - dy / pmax(r, 0.01) * 0.15
flow_norm <- pmax(sqrt(flow_x^2 + flow_y^2), 0.01)
df <- tibble::tibble(
  !!LON  := grid$lon,
  !!LAT  := grid$lat,
  !!U_KT := flow_x / flow_norm * speed,
  !!V_KT := flow_y / flow_norm * speed
)

# Plot: reads only df and the constants above
# Barb geometry in screen units (1 unit = 1 degree of longitude), so that staffs
# keep their true direction on a map-correct aspect (1 deg latitude is 1 / cos(lat) longer).
ASP       <- 1 / cos(mean(df[[LAT]], na.rm = TRUE) * pi / 180)
STAFF_LEN <- 2.0
BARB_LEN  <- 0.8
BARB_SP   <- 0.3

x0    <- df[[LON]]
y0    <- df[[LAT]]
spd   <- sqrt(df[[U_KT]]^2 + df[[V_KT]]^2)
ux    <- -df[[U_KT]] / pmax(spd, 1e-9)   # staff points to where the wind comes from
uy    <- -df[[V_KT]] / pmax(spd, 1e-9)
bx    <-  uy                             # barbs on the clockwise side of the staff
by    <- -ux

# Decompose the speed, rounded to 5 kt, into pennants (50), full (10) and half (5) barbs
spd_r  <- round(spd / 5) * 5
n50    <- spd_r %/% 50
n10    <- (spd_r %% 50) %/% 10
n5     <- (spd_r %% 10) / 5
counts <- ifelse(is.na(spd) | spd < 2.5, 0, n50 + n10 + n5)

# One row per feather: pennants from the tip, then full barbs, then half barbs
i    <- rep(seq_along(spd), counts)
slot <- sequence(counts) - 1
is_pen  <- slot < n50[i]
is_half <- slot >= n50[i] + n10[i]
pos  <- STAFF_LEN - (slot + (is_half & counts[i] == 1)) * BARB_SP
len  <- ifelse(is_half, 0.5 * BARB_LEN, BARB_LEN)

# Screen offsets -> data coordinates (latitude offsets divided by ASP)
feather <- data.frame(
  x    = x0[i] + pos * ux[i],
  y    = y0[i] + pos * uy[i] / ASP,
  xend = x0[i] + pos * ux[i] + len * bx[i],
  yend = y0[i] + (pos * uy[i] + len * by[i]) / ASP
)
staff <- data.frame(
  x = x0[counts > 0], y = y0[counts > 0],
  xend = x0[counts > 0] + STAFF_LEN * ux[counts > 0],
  yend = y0[counts > 0] + STAFF_LEN * uy[counts > 0] / ASP
)

# Pennants: triangle of tip, base on the staff, and the outer corner
pn <- is_pen
pennants <- data.frame(
  x      = c(x0[i][pn] + pos[pn] * ux[i][pn],
             x0[i][pn] + (pos[pn] - BARB_SP) * ux[i][pn],
             feather$xend[pn] - BARB_SP * ux[i][pn]),
  y      = c(y0[i][pn] + pos[pn] * uy[i][pn] / ASP,
             y0[i][pn] + (pos[pn] - BARB_SP) * uy[i][pn] / ASP,
             feather$yend[pn] - BARB_SP * uy[i][pn] / ASP),
  pen_id = rep(seq_len(sum(pn)), 3)
)

stations <- data.frame(x = x0, y = y0)
calm     <- stations[which(spd < 2.5), ]

p <- ggplot() +
  geom_point(data = stations, aes(x = x, y = y), color = BARB_COLOR, size = 0.8) +
  geom_segment(data = staff, aes(x = x, y = y, xend = xend, yend = yend),
               color = BARB_COLOR, linewidth = 0.6, lineend = "round") +
  geom_segment(data = feather[!is_pen, ],
               aes(x = x, y = y, xend = xend, yend = yend),
               color = BARB_COLOR, linewidth = 0.6, lineend = "round") +
  geom_polygon(data = pennants, aes(x = x, y = y, group = pen_id),
               fill = BARB_COLOR, color = BARB_COLOR, linewidth = 0.3) +
  geom_point(data = calm, aes(x = x, y = y), shape = 1, color = BARB_COLOR,
             size = 4, stroke = 0.8) +
  scale_x_continuous(breaks = scales::breaks_width(5),
                     labels = function(v) paste0(abs(v), "°W")) +
  scale_y_continuous(breaks = scales::breaks_width(5),
                     labels = function(v) paste0(v, "°N")) +
  coord_fixed(ratio = ASP,
              xlim = range(x0, na.rm = TRUE) + c(-2.6, 2.6),
              ylim = range(y0, na.rm = TRUE) + c(-1.9, 1.9)) +
  labs(
    title    = "Surface Winds · windbarb-basic · r · ggplot2 · anyplot.ai",
    subtitle = "half barb = 5 kt  ·  full barb = 10 kt  ·  pennant = 50 kt",
    x        = "Longitude",
    y        = "Latitude"
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background  = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major = element_line(color = GRID, linewidth = 0.3),
    panel.grid.minor = element_blank(),
    panel.border     = element_blank(),
    axis.line        = element_line(color = INK_SOFT, linewidth = 0.25),
    axis.ticks       = element_line(color = INK_SOFT, linewidth = 0.2),
    axis.title       = element_text(color = INK,      size = 10),
    axis.text        = element_text(color = INK_SOFT, size = 8),
    plot.title       = element_text(color = INK,      size = 12, face = "bold"),
    plot.subtitle    = element_text(color = INK_SOFT, size = 8),
    plot.margin      = margin(t = 10, r = 10, b = 8, l = 8)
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
