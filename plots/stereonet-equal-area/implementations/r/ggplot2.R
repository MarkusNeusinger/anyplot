#' anyplot.ai
#' stereonet-equal-area: Structural Geology Stereonet (Equal-Area Projection)
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(scales)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint palette: first categorical series is always brand green
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

NET_COL  <- alpha(INK, 0.10)   # faint equal-area net grid
PRIM_COL <- INK_SOFT           # primitive circle + ticks
CONT_COL <- alpha(INK, 0.50)   # density contour overlay

# Constants: lower-hemisphere Schmidt (equal-area) projection, a pure formula of
# the plot type. North is +y, East is +x, azimuth runs clockwise from North.
deg2rad <- function(d) d * pi / 180

# Equal-area radius of a downward line: r = sqrt(1 - sin(plunge)).
project_line <- function(trend, plunge) {
  z <- sin(deg2rad(plunge))            # downward direction cosine
  r <- sqrt(pmax(0, 1 - z))            # equal-area radial distance (primitive = 1)
  tr <- deg2rad(trend)
  data.frame(x = r * sin(tr), y = r * cos(tr))
}

# Project a downward unit vector given as (North, East, Down) components.
project_vec <- function(N, E, D) {
  r <- sqrt(pmax(0, 1 - D))
  h <- sqrt(N^2 + E^2)
  s <- ifelse(h > 0, r / h, 0)
  data.frame(x = E * s, y = N * s)
}

# Great circle of a plane (right-hand-rule strike, dip), lower hemisphere.
great_circle <- function(strike, dip, n = 160) {
  S  <- deg2rad(strike)
  Dr <- deg2rad(dip)
  # u = horizontal strike line, d = down-dip line; both unit and orthogonal.
  u <- c(cos(S), sin(S), 0)
  d <- c(-cos(Dr) * sin(S), cos(Dr) * cos(S), sin(Dr))
  phi <- seq(0, pi, length.out = n)   # lower-hemisphere half (Down >= 0)
  N <- cos(phi) * u[1] + sin(phi) * d[1]
  E <- cos(phi) * u[2] + sin(phi) * d[2]
  D <- cos(phi) * u[3] + sin(phi) * d[3]
  project_vec(N, E, D)
}

# Columns: set these to your table's column names
STRIKE        <- "Strike (°)"         # role: strike
DIP           <- "Dip (°)"            # role: dip
DIP_DIRECTION <- "Dip direction (°)"  # role: dip_direction
FEATURE_TYPE  <- "Feature type"       # role: feature_type

# Data: replace this block with your own table, for example df <- read.csv("measurements.csv", check.names = FALSE)
set.seed(42)
make_set <- function(n, strike_mu, strike_sd, dip_mu, dip_sd, label) {
  strike <- rnorm(n, strike_mu, strike_sd) %% 360
  tibble::tibble(
    !!STRIKE        := strike,
    !!DIP           := pmin(89, pmax(2, rnorm(n, dip_mu, dip_sd))),
    !!DIP_DIRECTION := (strike + 90) %% 360,
    !!FEATURE_TYPE  := label
  )
}

df <- bind_rows(
  make_set(22, 42,  12, 24, 6, "Bedding"),
  make_set(18, 118, 9,  80, 6, "Joint Set 1"),
  make_set(16, 205, 10, 74, 7, "Joint Set 2"),
  make_set(12, 312, 11, 58, 8, "Fault")
)

# Plot: reads only df and the constants above
df[[FEATURE_TYPE]] <- factor(df[[FEATURE_TYPE]], levels = unique(df[[FEATURE_TYPE]]))
type_levels <- levels(df[[FEATURE_TYPE]])

# Equal-area net grid: meridians + small circles about the E-W axis
net_arcs <- list()
gi <- 0
lambda <- seq(0, pi, length.out = 120)
for (g in seq(-80, 80, 10)) {           # meridians: great circles through E & W
  gr <- deg2rad(g)
  N <- sin(lambda) * -sin(gr)
  E <- cos(lambda)
  D <- sin(lambda) * cos(gr)
  gi <- gi + 1
  net_arcs[[gi]] <- transform(project_vec(N, E, D), grp = gi)
}
for (b in seq(10, 170, 10)) {           # small circles: cones about the E-W axis
  br <- deg2rad(b)
  N <- sin(br) * cos(lambda)
  E <- rep(cos(br), length(lambda))
  D <- sin(br) * sin(lambda)
  gi <- gi + 1
  net_arcs[[gi]] <- transform(project_vec(N, E, D), grp = gi)
}
net <- bind_rows(net_arcs)

# Primitive circle, perimeter ticks, cardinal labels
ct <- seq(0, 2 * pi, length.out = 400)
primitive <- data.frame(x = cos(ct), y = sin(ct))

ang   <- seq(0, 350, 10)
major <- ang %% 90 == 0
ticks <- data.frame(
  x0 = sin(deg2rad(ang)),
  y0 = cos(deg2rad(ang)),
  x1 = sin(deg2rad(ang)) * ifelse(major, 1.06, 1.035),
  y1 = cos(deg2rad(ang)) * ifelse(major, 1.06, 1.035)
)

cardinal <- data.frame(
  lab = c("E", "S", "W"),
  ang = c(90, 180, 270)
)
cardinal$x <- sin(deg2rad(cardinal$ang)) * 1.13
cardinal$y <- cos(deg2rad(cardinal$ang)) * 1.13

# Poles to planes: plunge 90 - dip, trend opposite the dip direction
poles <- df
pole_xy <- project_line((poles[[DIP_DIRECTION]] + 180) %% 360, 90 - poles[[DIP]])
poles$x <- pole_xy$x
poles$y <- pole_xy$y

# Great circles for every plane (coloured by feature type)
planes_list <- vector("list", nrow(df))
for (i in seq_len(nrow(df))) {
  arc <- great_circle(df[[STRIKE]][i], df[[DIP]][i])
  arc$grp <- i
  arc[[FEATURE_TYPE]] <- df[[FEATURE_TYPE]][i]
  planes_list[[i]] <- arc
}
planes <- bind_rows(planes_list)

# Density field over the projected poles (Kamb-style clustering)
pole_plunge <- 90 - poles[[DIP]]
pole_trend  <- deg2rad((poles[[DIP_DIRECTION]] + 180) %% 360)
pole_vec <- cbind(cos(deg2rad(pole_plunge)) * cos(pole_trend),   # North
                  cos(deg2rad(pole_plunge)) * sin(pole_trend),   # East
                  sin(deg2rad(pole_plunge)))                     # Down

# Kamb contouring: a counting circle covering a fraction A of the net is centred
# on every grid direction; the count is compared with its expectation under a
# uniform distribution, in multiples of sigma.
pole_vec <- pole_vec[stats::complete.cases(pole_vec), , drop = FALSE]   # skip planes with a missing value
n_poles <- nrow(pole_vec)
kamb_A  <- 9 / (n_poles + 9)
kamb_E  <- n_poles * kamb_A
kamb_sd <- sqrt(n_poles * kamb_A * (1 - kamb_A))
gx <- seq(-1, 1, length.out = 160)
grid <- expand.grid(x = gx, y = gx)
rr <- sqrt(grid$x^2 + grid$y^2)
inside <- rr <= 1
g_down <- 1 - rr^2                       # inverse of r = sqrt(1 - Down)
g_h    <- sqrt(pmax(0, 1 - g_down^2))
g_vec  <- cbind(ifelse(rr > 0, grid$y / rr, 0) * g_h,
                ifelse(rr > 0, grid$x / rr, 0) * g_h,
                g_down)
counts <- rowSums(abs(g_vec %*% t(pole_vec)) >= 1 - kamb_A)   # poles are axes: |cos|
grid$z <- (counts - kamb_E) / kamb_sd
grid$z[!inside] <- NA                    # clip to the primitive circle
sigma_levels <- seq(2, max(2, floor(max(grid$z, na.rm = TRUE) / 2) * 2), by = 2)

p <- ggplot() +
  geom_path(data = net, aes(x, y, group = grp),
            color = NET_COL, linewidth = 0.3) +
  geom_path(data = primitive, aes(x, y),
            color = PRIM_COL, linewidth = 0.8) +
  geom_segment(data = ticks, aes(x = x0, y = y0, xend = x1, yend = y1),
               color = PRIM_COL, linewidth = 0.5) +
  geom_path(data = planes, aes(x, y, group = grp, color = .data[[FEATURE_TYPE]]),
            linewidth = 0.45, alpha = 0.30) +
  geom_contour(data = grid, aes(x, y, z = z),
               color = CONT_COL, linewidth = 0.5, breaks = sigma_levels) +
  geom_point(data = poles, aes(x, y, color = .data[[FEATURE_TYPE]]),
             size = 2.8, alpha = 0.95, stroke = 0.4) +
  annotate("text", x = 0, y = 1.155, label = "N",
           color = INK, fontface = "bold", size = 6.5) +
  geom_text(data = cardinal, aes(x, y, label = lab),
            color = INK_SOFT, size = 4.6) +
  scale_color_manual(values = rep_len(IMPRINT_PALETTE, length(type_levels)), name = FEATURE_TYPE) +
  coord_fixed(xlim = c(-1.2, 1.2), ylim = c(-1.2, 1.24),
              expand = FALSE, clip = "off") +
  labs(
    title    = "stereonet-equal-area · r · ggplot2 · anyplot.ai",
    subtitle = "Lower-hemisphere Schmidt net — poles, planes & Kamb density contours (2σ steps)"
  ) +
  guides(color = guide_legend(override.aes = list(linewidth = 0, size = 5, alpha = 1))) +
  theme_void(base_size = 8) +
  theme(
    plot.background  = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background = element_rect(fill = PAGE_BG, color = NA),
    plot.title       = element_text(color = INK, size = 14, hjust = 0.5,
                                    margin = margin(b = 4)),
    plot.subtitle    = element_text(color = INK_SOFT, size = 10, hjust = 0.5,
                                    margin = margin(b = 6)),
    legend.position  = "bottom",
    legend.title     = element_text(color = INK, size = 11),
    legend.text      = element_text(color = INK_SOFT, size = 10),
    legend.key       = element_rect(fill = PAGE_BG, color = NA),
    plot.margin      = margin(14, 14, 10, 14)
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
