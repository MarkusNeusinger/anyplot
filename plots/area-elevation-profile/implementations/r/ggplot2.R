#' anyplot.ai
#' area-elevation-profile: Terrain Elevation Profile Along Transect
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(scales)
library(ragg)
library(grid)

# --- Theme tokens -----------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)
# Imprint palette
IMPRINT_PALETTE <- c(
  "#009E73", "#C475FD", "#4467A3", "#BD8233",
  "#AE3030", "#2ABCCD", "#954477", "#99B314"
)

# Constants
TITLE      <- "area-elevation-profile · r · ggplot2 · anyplot.ai"
title_size <- max(round(12 * min(1, 67 / nchar(TITLE))), 8)

# Columns: set these to your table's column names
DISTANCE  <- "Distance (km)"   # role: distance
ELEVATION <- "Elevation (m)"   # role: elevation
START     <- "Start"           # role: start_name
END       <- "End"             # role: end_name
LANDMARK  <- "Landmark"        # role: landmark_name

# Data: replace this block with your own table, for example df <- read.csv("transect.csv", check.names = FALSE)
set.seed(42)
# Alpine traverse: 120 km transect, sampled every 250 m (481 points)
ctrl_km  <- c(0,    8,    18,   25,   30,   38,   45,   52,   60,   70,   78,   90,  105, 120)
ctrl_elv <- c(820, 1100, 1870, 2420, 2650, 2000, 2120, 1750, 2470, 2200, 2980, 1950, 1300, 1080)
sfn      <- splinefun(ctrl_km, ctrl_elv, method = "natural")
km       <- seq(0, 120, by = 0.25)
elv      <- pmax(sfn(km) + cumsum(rnorm(length(km), 0, 3)) * 0.25, 750)
# Landmarks sit on sample points: a name on that row, NA elsewhere. The three
# mountains (Aiguille Peak, Grand Col, Mont Rouge) snap to the highest sample
# within 3 km of their nominal distance, so each marker stands on its summit.
peaks    <- c(18, 30, 45, 60, 78)
names_lm <- c("Fontaine Col", "Aiguille Peak", "Lac Hut", "Grand Col", "Mont Rouge")
for (i in c(2, 4, 5)) {
  near     <- which(abs(km - peaks[i]) <= 3)
  peaks[i] <- km[near[which.max(elv[near])]]
}
df <- tibble::tibble(
  !!DISTANCE  := km,
  !!ELEVATION := elv,
  !!START     := "Serval",
  !!END       := "Les Marlettes",
  !!LANDMARK  := names_lm[match(km, peaks)]
)

# Plot: reads only df and the constants above
n          <- nrow(df)
elev_floor <- min(df[[ELEVATION]], na.rm = TRUE)
elev_top   <- max(df[[ELEVATION]], na.rm = TRUE)

# Landmark rows: interior names, plus the start and end rows named by their columns
label_name    <- df[[LANDMARK]]
label_name[1] <- df[[START]][1]
label_name[n] <- df[[END]][n]
landmarks     <- df[!is.na(label_name), ]
landmarks$label <- paste0(label_name[!is.na(label_name)], "\n",
                          round(landmarks[[ELEVATION]]), " m")
# Vertical labels sit right of their line; where the profile keeps climbing within
# the next 4 km (and at the last row) they sit left of it, clear of the line
ahead_max <- vapply(landmarks[[DISTANCE]], function(d) {
  max(df[[ELEVATION]][df[[DISTANCE]] >= d & df[[DISTANCE]] <= d + 4])
}, numeric(1))
climbing  <- ahead_max > landmarks[[ELEVATION]] + 15
climbing[1] <- FALSE  # the start row has no room on its left
left_side <- climbing | landmarks[[DISTANCE]] >= max(df[[DISTANCE]])
landmarks$lbl_vjust <- ifelse(left_side, -0.3, 1.3)
# Labels right of their line start above the highest profile point under their
# width (about 5 km), so a climbing profile (the start) never touches the text
span    <- elev_top - elev_floor
under   <- vapply(landmarks[[DISTANCE]], function(d) {
  max(df[[ELEVATION]][df[[DISTANCE]] >= d & df[[DISTANCE]] <= d + 5])
}, numeric(1))
landmarks$lbl_y <- ifelse(left_side, landmarks[[ELEVATION]] + 0.07 * span,
                          pmax(landmarks[[ELEVATION]] + 0.07 * span, under + 0.03 * span))

# Gradient from muted deep green at valley floor to bright brand green at peaks
terrain_fill <- linearGradient(
  colours = c(alpha("#006B4F", 0.40), alpha("#009E73", 0.65)),
  y1 = unit(0, "npc"), y2 = unit(1, "npc")
)

p <- ggplot(df, aes(x = .data[[DISTANCE]])) +
  # Terrain silhouette: gradient fill from the valley floor to the profile
  geom_ribbon(
    aes(ymin = -Inf, ymax = .data[[ELEVATION]]),
    fill = terrain_fill, color = NA
  ) +
  geom_line(
    aes(y = .data[[ELEVATION]]),
    color = IMPRINT_PALETTE[1], linewidth = 1.0
  ) +
  # Landmark dashed verticals
  geom_vline(
    data = landmarks, aes(xintercept = .data[[DISTANCE]]),
    color = INK_SOFT, linewidth = 0.4, linetype = "dashed"
  ) +
  # Landmark dots (open circle, page-bg fill for definition)
  geom_point(
    data = landmarks, aes(x = .data[[DISTANCE]], y = .data[[ELEVATION]]),
    shape = 21, size = 2.5,
    color = IMPRINT_PALETTE[1], fill = PAGE_BG, stroke = 1.2
  ) +
  # Landmark labels with name and elevation set vertically
  geom_text(
    data = landmarks,
    aes(x = .data[[DISTANCE]], y = lbl_y, label = label, vjust = lbl_vjust),
    color = INK, size = 3.0, hjust = 0, angle = 90, lineheight = 0.9
  ) +
  labs(
    title    = TITLE,
    subtitle = "Alpine Traverse · ~0× vertical exaggeration",
    x        = DISTANCE,
    y        = ELEVATION
  ) +
  scale_x_continuous(expand = expansion(mult = c(0.02, 0.04))) +
  scale_y_continuous(
    labels = scales::comma, expand = expansion(0),
    limits = c(elev_floor - 0.05 * (elev_top - elev_floor), elev_top + 0.45 * (elev_top - elev_floor))
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.y = element_line(color = GRID, linewidth = 0.3),
    panel.grid.major.x = element_blank(),
    panel.grid.minor   = element_blank(),
    panel.border       = element_blank(),
    axis.title         = element_text(color = INK, size = 10),
    axis.text          = element_text(color = INK_SOFT, size = 8),
    axis.line.x        = element_line(color = INK_SOFT, linewidth = 0.4),
    axis.line.y        = element_line(color = INK_SOFT, linewidth = 0.4),
    axis.ticks.x       = element_line(color = INK_SOFT, linewidth = 0.3),
    axis.ticks.y       = element_blank(),
    plot.title         = element_text(color = INK, size = title_size, hjust = 0.5),
    plot.subtitle      = element_text(color = INK_SOFT, size = 8, hjust = 0.5),
    plot.margin        = margin(28, 30, 15, 15, "pt")
  )

# Vertical exaggeration the picture really has: metres of ground per inch of panel
# width over metres of elevation per inch of panel height, from the axis ranges
# and the drawn panel size
panel_params <- ggplot_build(p)$layout$panel_params[[1]]
ragg::agg_png(tempfile(), width = 8, height = 4.5, units = "in", res = 100)
grid.newpage()
grid.draw(ggplotGrob(p))
downViewport(grep("^panel", unlist(strsplit(as.character(current.vpTree()), "[][(),>]+")), value = TRUE)[1])
panel_w <- convertWidth(unit(1, "npc"), "in", valueOnly = TRUE)
panel_h <- convertHeight(unit(1, "npc"), "in", valueOnly = TRUE)
invisible(dev.off())
exaggeration <- (diff(panel_params$x.range) * 1000 / panel_w) / (diff(panel_params$y.range) / panel_h)
p <- p + labs(subtitle = sprintf("Alpine Traverse · ~%d× vertical exaggeration", round(exaggeration)))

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
