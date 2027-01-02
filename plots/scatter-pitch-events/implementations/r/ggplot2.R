#' anyplot.ai
#' scatter-pitch-events: Soccer Pitch Event Map
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint palette — canonical order
IMPRINT_PALETTE <- c(
  "#009E73",  # 1 — brand green (passes)
  "#C475FD",  # 2 — lavender (shots)
  "#4467A3",  # 3 — blue (tackles)
  "#BD8233"   # 4 — ochre (interceptions)
)

# Pitch fill: pale green for light, deep dark-green for dark theme, so every Imprint mark stands off it
PITCH_FILL  <- if (THEME == "light") "#E3EFDA" else "#16351a"
PITCH_LINE  <- if (THEME == "light") "#3F6B35" else "#C8C8B8"

# Constants — FIFA pitch geometry in meters
PITCH_L  <- 105
PITCH_W  <- 68
GOAL_Y   <- PITCH_W / 2
PA_DEPTH <- 16.5; PA_HALF <- 20.16   # penalty area: 16.5 m deep, 40.32 m wide
GA_DEPTH <- 5.5;  GA_HALF <- 9.16    # goal area: 5.5 m deep, 18.32 m wide
PEN_SPOT <- 11
ARC_HALF <- acos((PA_DEPTH - PEN_SPOT) / 9.15)  # penalty arc meets the box line

# Columns: set these to your table's column names
X_POS   <- "Pitch length (m)"  # role: x
Y_POS   <- "Pitch width (m)"   # role: y
EVENT   <- "Event type"        # role: event_type
OUTCOME <- "Outcome"           # role: outcome
END_X   <- "End length (m)"    # role: end_x
END_Y   <- "End width (m)"     # role: end_y

# Data: replace this block with your own table, for example df <- read.csv("events.csv", check.names = FALSE)
set.seed(42)
n_events    <- 220
event_types <- c("pass", "shot", "tackle", "interception")
event_probs <- c(0.55, 0.12, 0.20, 0.13)
event       <- sample(event_types, n_events, replace = TRUE, prob = event_probs)

x <- rep(NA_real_, n_events)
y <- rep(NA_real_, n_events)
is_pass  <- event == "pass"
is_shot  <- event == "shot"
is_tack  <- event == "tackle"
is_inter <- event == "interception"

# Passes spread across the attacking two-thirds, shots in the attacking box,
# tackles in midfield and defence, interceptions in the defensive and middle thirds
x[is_pass]  <- runif(sum(is_pass), 30, 100);  y[is_pass]  <- runif(sum(is_pass), 4, 64)
x[is_shot]  <- runif(sum(is_shot), 82, 105);  y[is_shot]  <- runif(sum(is_shot), 13, 55)
x[is_tack]  <- runif(sum(is_tack), 20, 70);   y[is_tack]  <- runif(sum(is_tack), 5, 63)
x[is_inter] <- runif(sum(is_inter), 10, 65);  y[is_inter] <- runif(sum(is_inter), 5, 63)

# Outcome: passes/shots ~70% successful; tackles/interceptions ~60% successful
outcome <- ifelse(
  event %in% c("pass", "shot"),
  sample(c("successful", "unsuccessful"), n_events, replace = TRUE, prob = c(0.70, 0.30)),
  sample(c("successful", "unsuccessful"), n_events, replace = TRUE, prob = c(0.60, 0.40))
)

# End positions: passes drift forward, shots head toward the goal centre
end_x <- rep(NA_real_, n_events)
end_y <- rep(NA_real_, n_events)
end_x[is_pass] <- pmin(x[is_pass] + rnorm(sum(is_pass), 12, 6), PITCH_L)
end_y[is_pass] <- pmax(pmin(y[is_pass] + rnorm(sum(is_pass), 0, 8), PITCH_W), 0)
# Shots: successful ones end between the posts on the goal line; unsuccessful ones
# end on the line at least 2 m outside a post, and every third is stopped before it
POST_HALF  <- 3.66   # half the 7.32 m goal mouth
shot_ok    <- outcome[is_shot] == "successful"
shot_end_x <- rep(PITCH_L, sum(is_shot))
shot_end_y <- GOAL_Y + runif(sum(is_shot), -POST_HALF + 0.3, POST_HALF - 0.3)
n_miss     <- sum(!shot_ok)
miss_side  <- rep(c(-1, 1), length.out = n_miss)
shot_end_y[!shot_ok] <- GOAL_Y + miss_side * (POST_HALF + runif(n_miss, 2.5, 11))
blocked <- which(!shot_ok)[seq_len(n_miss) %% 3 == 0]
shot_end_x[blocked] <- x[is_shot][blocked] + (PITCH_L - x[is_shot][blocked]) * runif(length(blocked), 0.5, 0.85)
end_x[is_shot] <- shot_end_x
end_y[is_shot] <- shot_end_y

df <- tibble::tibble(
  !!X_POS   := x,
  !!Y_POS   := y,
  !!EVENT   := event,
  !!OUTCOME := outcome,
  !!END_X   := end_x,
  !!END_Y   := end_y
)

# Plot: reads only df and the constants above
arrow_df <- df[!is.na(df[[END_X]]), ]

title_str <- "scatter-pitch-events · r · ggplot2 · anyplot.ai"

p <- ggplot() +
  # --- Pitch background ---
  annotate("rect", xmin = 0, xmax = PITCH_L, ymin = 0, ymax = PITCH_W,
           fill = PITCH_FILL, color = PITCH_LINE, linewidth = 1.2) +
  # Halfway line
  annotate("segment", x = PITCH_L / 2, xend = PITCH_L / 2, y = 0, yend = PITCH_W,
           color = PITCH_LINE, linewidth = 0.8) +
  # Centre circle (radius 9.15m)
  annotate("path",
           x = PITCH_L / 2 + 9.15 * cos(seq(0, 2 * pi, length.out = 100)),
           y = GOAL_Y      + 9.15 * sin(seq(0, 2 * pi, length.out = 100)),
           color = PITCH_LINE, linewidth = 0.8) +
  # Centre spot
  annotate("point", x = PITCH_L / 2, y = GOAL_Y, color = PITCH_LINE, size = 1.5) +
  # Penalty and goal areas, right then left
  annotate("rect", xmin = PITCH_L - PA_DEPTH, xmax = PITCH_L,
           ymin = GOAL_Y - PA_HALF, ymax = GOAL_Y + PA_HALF,
           fill = NA, color = PITCH_LINE, linewidth = 0.8) +
  annotate("rect", xmin = PITCH_L - GA_DEPTH, xmax = PITCH_L,
           ymin = GOAL_Y - GA_HALF, ymax = GOAL_Y + GA_HALF,
           fill = NA, color = PITCH_LINE, linewidth = 0.8) +
  annotate("rect", xmin = 0, xmax = PA_DEPTH,
           ymin = GOAL_Y - PA_HALF, ymax = GOAL_Y + PA_HALF,
           fill = NA, color = PITCH_LINE, linewidth = 0.8) +
  annotate("rect", xmin = 0, xmax = GA_DEPTH,
           ymin = GOAL_Y - GA_HALF, ymax = GOAL_Y + GA_HALF,
           fill = NA, color = PITCH_LINE, linewidth = 0.8) +
  # Penalty spots (11m from each goal line)
  annotate("point", x = PITCH_L - PEN_SPOT, y = GOAL_Y, color = PITCH_LINE, size = 1.2) +
  annotate("point", x = PEN_SPOT, y = GOAL_Y, color = PITCH_LINE, size = 1.2) +
  # Penalty arcs (radius 9.15m from the spot, the part outside the box)
  {
    arc_angles <- pi + seq(-ARC_HALF, ARC_HALF, length.out = 60)
    annotate("path",
             x = PITCH_L - PEN_SPOT + 9.15 * cos(arc_angles),
             y = GOAL_Y + 9.15 * sin(arc_angles),
             color = PITCH_LINE, linewidth = 0.8)
  } +
  {
    arc_angles_l <- seq(-ARC_HALF, ARC_HALF, length.out = 60)
    annotate("path",
             x = PEN_SPOT + 9.15 * cos(arc_angles_l),
             y = GOAL_Y + 9.15 * sin(arc_angles_l),
             color = PITCH_LINE, linewidth = 0.8)
  } +
  # Corner arcs (radius 1m), each curving into the pitch
  {
    ca1 <- seq(0, pi / 2, length.out = 30)
    ca2 <- seq(-pi / 2, 0, length.out = 30)
    ca3 <- seq(pi, 3 * pi / 2, length.out = 30)
    ca4 <- seq(pi / 2, pi, length.out = 30)
    list(
      annotate("path", x = 0       + cos(ca1), y = 0       + sin(ca1), color = PITCH_LINE, linewidth = 0.6),
      annotate("path", x = 0       + cos(ca2), y = PITCH_W + sin(ca2), color = PITCH_LINE, linewidth = 0.6),
      annotate("path", x = PITCH_L + cos(ca3), y = PITCH_W + sin(ca3), color = PITCH_LINE, linewidth = 0.6),
      annotate("path", x = PITCH_L + cos(ca4), y = 0       + sin(ca4), color = PITCH_LINE, linewidth = 0.6)
    )
  } +
  # Goals (2.44m deep, outside the pitch)
  annotate("rect", xmin = PITCH_L, xmax = PITCH_L + 2.44,
           ymin = GOAL_Y - 3.66, ymax = GOAL_Y + 3.66,
           fill = NA, color = INK_SOFT, linewidth = 1.0) +
  annotate("rect", xmin = -2.44, xmax = 0,
           ymin = GOAL_Y - 3.66, ymax = GOAL_Y + 3.66,
           fill = NA, color = INK_SOFT, linewidth = 1.0) +

  # --- Arrows for every event with an end position (passes and shots) ---
  geom_segment(
    data = arrow_df,
    aes(x = .data[[X_POS]], y = .data[[Y_POS]],
        xend = .data[[END_X]], yend = .data[[END_Y]],
        color = .data[[EVENT]]),
    arrow = arrow(length = unit(0.009, "npc"), type = "closed"),
    alpha = 0.55, linewidth = 0.7, show.legend = FALSE
  ) +

  # --- Event markers ---
  geom_point(
    data = df,
    aes(x = .data[[X_POS]], y = .data[[Y_POS]],
        fill = .data[[EVENT]],
        shape = .data[[EVENT]],
        alpha = .data[[OUTCOME]]),
    color = INK,
    size = 2.6,
    stroke = 0.5
  ) +

  scale_color_manual(
    guide  = "none",
    values = c(
      "pass"          = IMPRINT_PALETTE[1],
      "shot"          = IMPRINT_PALETTE[2],
      "tackle"        = IMPRINT_PALETTE[3],
      "interception"  = IMPRINT_PALETTE[4]
    ),
    labels = c("pass" = "Pass", "shot" = "Shot",
               "tackle" = "Tackle", "interception" = "Interception")
  ) +
  scale_fill_manual(
    name   = EVENT,
    values = c(
      "pass"          = IMPRINT_PALETTE[1],
      "shot"          = IMPRINT_PALETTE[2],
      "tackle"        = IMPRINT_PALETTE[3],
      "interception"  = IMPRINT_PALETTE[4]
    ),
    labels = c("pass" = "Pass", "shot" = "Shot",
               "tackle" = "Tackle", "interception" = "Interception")
  ) +
  scale_shape_manual(
    name   = EVENT,
    values = c(
      "pass"          = 21,  # circle
      "shot"          = 23,  # diamond
      "tackle"        = 24,  # triangle up
      "interception"  = 22   # square
    ),
    labels = c("pass" = "Pass", "shot" = "Shot",
               "tackle" = "Tackle", "interception" = "Interception")
  ) +
  scale_alpha_manual(
    name   = OUTCOME,
    values = c("successful" = 0.90, "unsuccessful" = 0.50),
    labels = c("successful" = "Successful", "unsuccessful" = "Unsuccessful")
  ) +

  # Outcome keys in the ink colour so they show on both legend backgrounds
  guides(alpha = guide_legend(override.aes = list(fill = INK, color = INK, shape = 21))) +

  # Correct aspect ratio: 105m wide, 68m tall
  coord_fixed(ratio = 1, xlim = c(-3.5, PITCH_L + 3.5), ylim = c(-1, PITCH_W + 1), expand = FALSE) +

  labs(
    title = title_str,
    x = X_POS,
    y = Y_POS
  ) +

  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major  = element_blank(),
    panel.grid.minor  = element_blank(),
    panel.border      = element_blank(),
    axis.title        = element_text(color = INK,      size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    axis.ticks        = element_line(color = INK_SOFT),
    plot.title        = element_text(color = INK,      size = 12,
                                     margin = margin(b = 8)),
    legend.background = element_rect(fill = ELEVATED_BG, color = INK_SOFT,
                                     linewidth = 0.4),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.title      = element_text(color = INK,      size = 9),
    legend.position   = "right",
    legend.key        = element_rect(fill = NA),
    plot.margin       = margin(8, 8, 8, 8)
  )

ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)
