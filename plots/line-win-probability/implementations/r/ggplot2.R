#' anyplot.ai
#' line-win-probability: Win Probability Chart
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(scales)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"

# Imprint palette: all eight positions, canonical order
IMPRINT_PALETTE <- c(
  "#009E73",  # 1 - brand green (home team winning zone)
  "#C475FD",  # 2
  "#4467A3",  # 3
  "#BD8233",  # 4
  "#AE3030",  # 5 - matte red (away team winning zone, semantic loss colour)
  "#2ABCCD",  # 6
  "#954477",  # 7
  "#99B314"   # 8
)
HOME_COLOR <- IMPRINT_PALETTE[1]
AWAY_COLOR <- IMPRINT_PALETTE[5]

# Constants
HOME_TEAM  <- "Hawks"
AWAY_TEAM  <- "Wolves"
FINAL_TEXT <- "Final: Hawks 108 – Wolves 101"
TOSS_UP    <- 0.5                                   # win probability of an even game
FILL_ALPHA <- if (THEME == "light") 0.18 else 0.34  # keeps the zone fills visible on the dark page

# Columns: set these to your table's column names
GAME_TIME <- "Game time (minutes)"     # role: game_time
WIN_PROB  <- "Hawks win probability"   # role: win_probability
EVENT     <- "Key event"               # role: event

# Data: replace this block with your own table, for example df <- read.csv("game.csv", check.names = FALSE)
set.seed(42)
# Spline control points encode the game: the Wolves run 10-0 in Q2, the Hawks storm back
# in Q3 and seal it with back-to-back 3-pointers in Q4.
ctrl_t <- c(0,    5,    10,   15,   19,   22,   26,   30,   34,   38,   42,   45,   48)
ctrl_p <- c(0.50, 0.54, 0.58, 0.52, 0.36, 0.40, 0.52, 0.66, 0.60, 0.68, 0.61, 0.82, 0.99)
minute <- seq(0, 48, length.out = 250)
prob   <- splinefun(ctrl_t, ctrl_p, method = "natural")(minute) + rnorm(250, 0, 0.012)
event  <- rep(NA_character_, length(minute))
event_at <- c(19, 29, 44)
event[sapply(event_at, \(t) which.min(abs(minute - t)))] <-
  c("Wolves 10-0 run", "Hawks 8-2 run\nto regain lead", "Back-to-back\n3-pointers")
df <- tibble::tibble(
  !!GAME_TIME := minute,
  !!WIN_PROB  := pmin(pmax(prob, 0.03), 1),
  !!EVENT     := event
)

# Plot: reads only df and the constants above
game_end <- max(df[[GAME_TIME]], na.rm = TRUE)
quarter_starts <- seq(0, game_end, length.out = 5)[1:4]
quarter_ticks  <- c(quarter_starts, game_end)
events <- df[!is.na(df[[EVENT]]), ]
# Labels of a late, steep surge sit left of their marker so the line stays clear of the text
late_event <- events[[GAME_TIME]] > 0.85 * game_end
events$label_vjust <- ifelse(events[[WIN_PROB]] < TOSS_UP, 2.3, -0.5)
events$label_vjust[late_event] <- 0.5
events$label_hjust <- ifelse(late_event, 1, 0.5)
events$label_x     <- events[[GAME_TIME]] - ifelse(late_event, 1.0, 0)
plot_title <- "line-win-probability · r · ggplot2 · anyplot.ai"

p <- ggplot(df, aes(x = .data[[GAME_TIME]], y = .data[[WIN_PROB]])) +
  # Home zone: between the toss-up line and the win probability while the home team leads
  geom_ribbon(
    aes(ymin = TOSS_UP, ymax = pmax(.data[[WIN_PROB]], TOSS_UP)),
    fill = HOME_COLOR, alpha = FILL_ALPHA
  ) +
  # Away zone: between the win probability and the toss-up line while the away team leads
  geom_ribbon(
    aes(ymin = pmin(.data[[WIN_PROB]], TOSS_UP), ymax = TOSS_UP),
    fill = AWAY_COLOR, alpha = FILL_ALPHA
  ) +
  geom_vline(
    xintercept = quarter_starts[-1],
    color = INK_MUTED, linewidth = 0.35, linetype = "dotted"
  ) +
  geom_hline(yintercept = TOSS_UP, color = INK_SOFT, linewidth = 0.55, linetype = "dashed") +
  geom_line(color = HOME_COLOR, linewidth = 1.0) +
  geom_point(
    data = events, shape = 21, size = 3.2,
    fill = ELEVATED_BG, color = INK, stroke = 0.8
  ) +
  geom_text(
    data = events,
    aes(x = label_x, label = .data[[EVENT]], vjust = label_vjust, hjust = label_hjust),
    color = INK, size = 3.3, lineheight = 0.9
  ) +
  # Quarter labels inside the top of each quarter
  annotate(
    "text", x = quarter_starts + 0.4, y = 0.965,
    label = paste0("Q", seq_along(quarter_starts)),
    color = INK_MUTED, size = 3.1, hjust = 0
  ) +
  # Zone labels
  annotate("text", x = 0.8, y = 0.88, label = paste(HOME_TEAM, "winning"),
    color = HOME_COLOR, size = 3.5, hjust = 0, fontface = "bold") +
  annotate("text", x = 0.8, y = 0.12, label = paste(AWAY_TEAM, "winning"),
    color = AWAY_COLOR, size = 3.5, hjust = 0, fontface = "bold") +
  # Final score, bottom right where the line has left the area
  annotate("text", x = game_end - 0.8, y = 0.06, label = FINAL_TEXT,
    color = INK_SOFT, size = 3.3, hjust = 1) +
  scale_y_continuous(
    labels = scales::percent_format(accuracy = 1),
    limits = c(0, 1),
    breaks = seq(0, 1, by = 0.25),
    expand = c(0, 0)
  ) +
  scale_x_continuous(
    limits = range(df[[GAME_TIME]], na.rm = TRUE),
    breaks = quarter_ticks,
    labels = paste0(round(quarter_ticks), "'"),
    expand = c(0.005, 0)
  ) +
  labs(title = plot_title, x = GAME_TIME, y = WIN_PROB) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.y = element_line(color = INK_MUTED, linewidth = 0.2),
    panel.grid.major.x = element_blank(),
    panel.grid.minor   = element_blank(),
    panel.border       = element_blank(),
    axis.line.x        = element_line(color = INK_SOFT, linewidth = 0.4),
    axis.line.y        = element_line(color = INK_SOFT, linewidth = 0.4),
    axis.title         = element_text(color = INK, size = 10),
    axis.text          = element_text(color = INK_SOFT, size = 8),
    plot.title         = element_text(color = INK, size = 12, margin = margin(b = 10)),
    plot.margin        = margin(t = 16, r = 20, b = 12, l = 12)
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
