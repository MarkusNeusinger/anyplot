#' anyplot.ai
#' scatter-shot-chart: Basketball Shot Chart
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-06-21

library(ggplot2)
library(ragg)

# Theme tokens (Imprint palette — see prompts/default-style-guide.md)
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
COURT_LINE  <- if (THEME == "light") "#8A8880" else "#6A6960"

# Imprint palette — semantic color assignment for shot outcomes
COLOR_MADE   <- "#009E73"  # brand green (position 1) — positive outcome
COLOR_MISSED <- "#AE3030"  # matte red (semantic anchor) — negative outcome

# Category labels
MADE       <- "Made"
MISSED     <- "Missed"
FREE_THROW <- "free throw"

# NBA half-court dimensions in feet (basket center = origin)
BASELINE_Y   <- -4.75
COURT_H      <- 42.25
COURT_W      <- 25.0
THREE_R      <- 23.75
CORNER_X     <- 22.0
CORNER_Y_TOP <- sqrt(THREE_R^2 - CORNER_X^2)  # ~8.95 ft — arc/corner junction
FT_Y         <- 15.0
PAINT_W      <- 8.0
RESTRICT_R   <- 4.0
FT_CIRC_R    <- 6.0
BASKET_R     <- 0.75
ARC_ALPHA    <- acos(CORNER_X / THREE_R)  # angle where the arc meets the corner lines

# Columns: set these to your table's column names
SHOT_X    <- "x (ft from basket)"  # role: x
SHOT_Y    <- "y (ft from basket)"  # role: y
OUTCOME   <- "Outcome"             # role: made
SHOT_TYPE <- "Shot type"           # role: shot_type

# Data: replace this block with your own table, for example df <- read.csv("shots.csv", check.names = FALSE)
set.seed(42)
n_shots   <- 300
shot_type <- sample(c("2-pointer", "3-pointer", FREE_THROW),
                    n_shots, replace = TRUE, prob = c(0.60, 0.30, 0.10))
n_2pt <- sum(shot_type == "2-pointer")
n_3pt <- sum(shot_type == "3-pointer")
n_ft  <- sum(shot_type == FREE_THROW)

# 2-pointers: distributed inside the three-point arc
ang_2 <- runif(n_2pt, 0, pi)
r_2   <- runif(n_2pt, 1.5, 21.0)
x_2   <- r_2 * cos(ang_2)
y_2   <- r_2 * sin(ang_2)

# 3-pointers: above-the-break and corner variants
is_corner <- runif(n_3pt) < 0.25
ang_ab    <- runif(n_3pt, ARC_ALPHA, pi - ARC_ALPHA)
r_ab      <- runif(n_3pt, THREE_R + 0.3, THREE_R + 2.5)
x_corn    <- sample(c(-1L, 1L), n_3pt, replace = TRUE) * runif(n_3pt, 22.2, 24.5)
y_corn    <- runif(n_3pt, BASELINE_Y + 0.3, 7.5)
x_3       <- ifelse(is_corner, x_corn, r_ab * cos(ang_ab))
y_3       <- ifelse(is_corner, y_corn, r_ab * sin(ang_ab))

# Free throws: clustered at the free-throw line
x_ft_d <- rnorm(n_ft, 0, 0.4)
y_ft_d <- rnorm(n_ft, FT_Y, 0.4)

shot_x    <- pmax(-24.5, pmin(24.5, c(x_2, x_3, x_ft_d)))
shot_y    <- pmax(BASELINE_Y + 0.2, pmin(COURT_H - 0.5, c(y_2, y_3, y_ft_d)))
shot_kind <- c(rep("2-pointer", n_2pt), rep("3-pointer", n_3pt), rep(FREE_THROW, n_ft))

# Shot outcomes with realistic field-goal percentages
fg_prob <- ifelse(shot_kind == FREE_THROW, 0.78,
           ifelse(shot_kind == "3-pointer",  0.37, 0.47))
df <- tibble::tibble(
  !!SHOT_X    := shot_x,
  !!SHOT_Y    := shot_y,
  !!SHOT_TYPE := shot_kind,
  !!OUTCOME   := factor(ifelse(runif(n_shots) < fg_prob, MADE, MISSED),
                        levels = c(MADE, MISSED))
)

# Sort so missed shots render first (bottom layer), made shots on top
df <- df[order(df[[OUTCOME]], decreasing = TRUE), ]

# Plot: reads only df and the constants above
# Zone classification for efficiency callouts
dist       <- sqrt(df[[SHOT_X]]^2 + df[[SHOT_Y]]^2)
is_corner3 <- abs(df[[SHOT_X]]) >= CORNER_X & df[[SHOT_Y]] <= CORNER_Y_TOP
is_3pt     <- dist >= THREE_R | is_corner3
is_paint   <- !is_3pt & abs(df[[SHOT_X]]) <= PAINT_W & df[[SHOT_Y]] <= FT_Y
zone <- ifelse(df[[SHOT_TYPE]] == FREE_THROW, "ft",
        ifelse(is_corner3, "corner3",
        ifelse(is_3pt, "above3",
        ifelse(is_paint, "paint", "mid"))))

# FG% per zone
zone_fg <- function(z) sprintf("%.0f%%", 100 * mean(df[[OUTCOME]][zone == z] == MADE))
overall_made <- round(100 * mean(df[[OUTCOME]] == MADE))
subtitle_str <- sprintf("%d%% FG overall | %d shots | Hypothetical Season",
                        overall_made, nrow(df))

# Court geometry data frames
arc_angles <- seq(ARC_ALPHA, pi - ARC_ALPHA, length.out = 200)
df_arc <- data.frame(
  x = THREE_R * cos(arc_angles),
  y = THREE_R * sin(arc_angles)
)
df_ft_top <- data.frame(
  x = FT_CIRC_R * cos(seq(0, pi, length.out = 80)),
  y = FT_Y + FT_CIRC_R * sin(seq(0, pi, length.out = 80))
)
df_ft_bot <- data.frame(
  x = FT_CIRC_R * cos(seq(pi, 2 * pi, length.out = 80)),
  y = FT_Y + FT_CIRC_R * sin(seq(pi, 2 * pi, length.out = 80))
)
df_ra <- data.frame(
  x = RESTRICT_R * cos(seq(0, pi, length.out = 60)),
  y = RESTRICT_R * sin(seq(0, pi, length.out = 60))
)
df_basket <- data.frame(
  x = BASKET_R * cos(seq(0, 2 * pi, length.out = 60)),
  y = BASKET_R * sin(seq(0, 2 * pi, length.out = 60))
)
df_court <- data.frame(
  x = c(-COURT_W, COURT_W, COURT_W, -COURT_W, -COURT_W),
  y = c(BASELINE_Y, BASELINE_Y, COURT_H, COURT_H, BASELINE_Y)
)
df_key <- data.frame(
  x = c(-PAINT_W, PAINT_W, PAINT_W, -PAINT_W, -PAINT_W),
  y = c(BASELINE_Y, BASELINE_Y, FT_Y, FT_Y, BASELINE_Y)
)

p <- ggplot() +
  # Court boundary
  geom_path(data = df_court, aes(x, y),
            color = COURT_LINE, linewidth = 0.7) +
  # Paint / key rectangle
  geom_path(data = df_key, aes(x, y),
            color = COURT_LINE, linewidth = 0.7) +
  # Corner three-point lines (straight vertical portions at x = ±22)
  annotate("segment",
           x    = c(-CORNER_X, CORNER_X),
           xend = c(-CORNER_X, CORNER_X),
           y    = c(BASELINE_Y, BASELINE_Y),
           yend = c(CORNER_Y_TOP, CORNER_Y_TOP),
           color = COURT_LINE, linewidth = 0.7) +
  # Three-point arc
  geom_path(data = df_arc, aes(x, y),
            color = COURT_LINE, linewidth = 0.7) +
  # Free-throw circle — solid top half (above key)
  geom_path(data = df_ft_top, aes(x, y),
            color = COURT_LINE, linewidth = 0.7) +
  # Free-throw circle — dashed bottom half (inside key)
  geom_path(data = df_ft_bot, aes(x, y),
            color = COURT_LINE, linewidth = 0.7, linetype = "dashed") +
  # Restricted area arc
  geom_path(data = df_ra, aes(x, y),
            color = COURT_LINE, linewidth = 0.7) +
  # Backboard
  annotate("segment",
           x = -3, xend = 3,
           y = BASELINE_Y + 0.5, yend = BASELINE_Y + 0.5,
           color = COURT_LINE, linewidth = 1.4) +
  # Basket (rim circle)
  geom_path(data = df_basket, aes(x, y),
            color = COURT_LINE, linewidth = 1.0) +
  # Shot attempts — missed drawn first, made on top for visibility
  geom_point(data = df,
             aes(x = .data[[SHOT_X]], y = .data[[SHOT_Y]],
                 color = .data[[OUTCOME]], shape = .data[[OUTCOME]]),
             size = 2.5, alpha = 0.75, stroke = 0.8) +
  # Color and shape scales (redundant encoding for colorblind accessibility)
  scale_color_manual(
    name   = OUTCOME,
    values = setNames(c(COLOR_MADE, COLOR_MISSED), c(MADE, MISSED))
  ) +
  scale_shape_manual(
    name   = OUTCOME,
    values = setNames(c(16, 4), c(MADE, MISSED))
  ) +
  # Zone efficiency callouts — FG% per court zone for storytelling (DE-03)
  annotate("label", x = 0, y = 11,
           label = paste0("Paint\n", zone_fg("paint")),
           color = INK_SOFT, fill = ELEVATED_BG, linewidth = 0.25, border.colour = COURT_LINE,
           size = 3.4, lineheight = 1.1) +
  annotate("label", x = 0, y = 20.6,
           label = paste0("Mid-Range\n", zone_fg("mid")),
           color = INK_SOFT, fill = ELEVATED_BG, linewidth = 0.25, border.colour = COURT_LINE,
           size = 3.4, lineheight = 1.1) +
  annotate("label", x = 0, y = 31,
           label = paste0("3-Pt Arc\n", zone_fg("above3")),
           color = INK_SOFT, fill = ELEVATED_BG, linewidth = 0.25, border.colour = COURT_LINE,
           size = 3.4, lineheight = 1.1) +
  annotate("text", x = -23.5, y = 15, label = zone_fg("corner3"),
           color = INK_SOFT, size = 3.2, angle = 90) +
  annotate("text", x = 23.5, y = 15, label = zone_fg("corner3"),
           color = INK_SOFT, size = 3.2, angle = 90) +
  # 1:1 aspect ratio — court must not be distorted
  coord_fixed(ratio = 1, xlim = c(-26, 26), ylim = c(-6, 44)) +
  labs(
    title    = "scatter-shot-chart · r · ggplot2 · anyplot.ai",
    subtitle = subtitle_str
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid        = element_blank(),
    panel.border      = element_blank(),
    axis.title        = element_blank(),
    axis.text         = element_blank(),
    axis.ticks        = element_blank(),
    plot.title        = element_text(color = INK, size = 12, hjust = 0.5,
                                     face = "bold", margin = margin(b = 4)),
    plot.subtitle     = element_text(color = INK_SOFT, size = 8, hjust = 0.5,
                                     margin = margin(b = 8)),
    legend.background = element_rect(fill = ELEVATED_BG, color = INK_SOFT,
                                     linewidth = 0.3),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.title      = element_text(color = INK, size = 9),
    legend.position          = "inside",
    legend.position.inside   = c(0.88, 0.90),
    legend.justification.inside = c(1, 1),
    plot.margin       = margin(12, 12, 12, 12, "pt")
  )

# Save — square canvas (2400×2400 px) for undistorted court geometry
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)
