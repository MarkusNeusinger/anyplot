#' anyplot.ai
#' line-marey-timetable: Marey Train Schedule (Time-Distance Diagram)
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 86/100 | Created: 2026-12-23

library(ggplot2)
library(dplyr)
library(scales)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.12)

# Imprint palette: all eight positions, one per direction in data order
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
TRIP      <- "Trip"                      # role: trip_id
STATION   <- "Station"                   # role: station
DISTANCE  <- "Distance along line (km)"  # role: distance_km
TIME      <- "Time of day"               # role: time
DIRECTION <- "Direction"                 # role: direction

# Data: replace this block with your own table, for example df <- read.csv("timetable.csv", check.names = FALSE)
# A works railway along an industrial corridor: shift-worker shuttles stop
# everywhere, block expresses stop at two plants and overtake waiting shuttles.
stations <- c("Quarry Junction", "Lime Kilns", "Ore Yard", "Coke Works", "Blast Furnace",
              "Steel Plant", "Rolling Mill", "Foundry Lane", "Turbine Works",
              "Assembly Hall", "Port Wharf")
km <- c(0, 4.2, 9.8, 13.1, 19.6, 24.0, 31.5, 35.2, 41.8, 47.5, 55.0)
track_limit <- c(70, 80, 60, 75, 70, 85, 65, 80, 75, 70)  # km/h on each segment
express_stops <- c("Steel Plant", "Assembly Hall")

plan_trip <- function(id, start, dir, express) {
  path <- if (dir == "Southbound") seq_along(km) else rev(seq_along(km))
  seg <- if (dir == "Southbound") seq_along(track_limit) else rev(seq_along(track_limit))
  run <- if (express) round(diff(km)[seg] / (track_limit[seg] * 1.25) * 60) else
    round(diff(km)[seg] / track_limit[seg] * 60 + 1)
  dwell <- if (express) 2 * (stations[path] %in% express_stops) else rep(1, length(path))
  dwell[c(1, length(path))] <- 0
  arr <- start + c(0, cumsum(run + dwell[-length(path)]))
  data.frame(id = id, dir = dir, express = express, stn = path, arr = arr, dep = arr + dwell)
}

trips <- c(
  lapply(seq(300, 510, 30), \(t) plan_trip(sprintf("T%d", 101 + (t - 300) / 15), t, "Southbound", FALSE)),
  lapply(seq(315, 495, 60), \(t) plan_trip(sprintf("X%d", 201 + (t - 315) / 30), t, "Southbound", TRUE)),
  lapply(seq(310, 520, 30), \(t) plan_trip(sprintf("T%d", 102 + (t - 310) / 15), t, "Northbound", FALSE)),
  lapply(seq(350, 530, 60), \(t) plan_trip(sprintf("X%d", 202 + (t - 350) / 30), t, "Northbound", TRUE))
)

# Two tracks: a shuttle that an express would catch waits at its last station
# until the express has passed, plus two minutes of signal headway
for (s in which(!sapply(trips, \(x) x$express[1]))) {
  for (e in which(sapply(trips, \(x) x$express[1] && x$dir[1] == trips[[s]]$dir[1]))) {
    sh <- trips[[s]]
    ex <- trips[[e]]
    if (ex$dep[1] <= sh$dep[1]) next
    k <- which(ex$arr[-1] <= sh$arr[-1] + 2)[1] + 1
    if (is.na(k)) next
    shift <- max(0, ex$dep[k - 1] + 2 - sh$dep[k - 1])
    sh$dep[k - 1] <- sh$dep[k - 1] + shift
    sh$arr[k:nrow(sh)] <- sh$arr[k:nrow(sh)] + shift
    sh$dep[k:nrow(sh)] <- sh$dep[k:nrow(sh)] + shift
    trips[[s]] <- sh
  }
}

events <- bind_rows(trips) |>
  tidyr::pivot_longer(c(arr, dep), names_to = "event", values_to = "minute") |>
  distinct(id, stn, minute, .keep_all = TRUE)

df <- tibble::tibble(
  !!TRIP      := events$id,
  !!STATION   := stations[events$stn],
  !!DISTANCE  := km[events$stn],
  !!TIME      := as.POSIXct("2024-03-04", tz = "UTC") + events$minute * 60,
  !!DIRECTION := events$dir
)

# Plot: reads only df and the constants above
df <- df |>
  mutate(across(all_of(DIRECTION), \(v) factor(v, levels = unique(v)))) |>
  arrange(.data[[TRIP]], .data[[TIME]])

station_axis <- df |>
  distinct(across(all_of(c(STATION, DISTANCE)))) |>
  filter(!is.na(.data[[DISTANCE]]), !is.na(.data[[STATION]])) |>
  arrange(.data[[DISTANCE]])

span <- as.numeric(range(df[[TIME]], na.rm = TRUE))
hour_breaks <- as.POSIXct(seq(floor(span[1] / 3600), ceiling(span[2] / 3600)) * 3600,
                          origin = "1970-01-01", tz = "UTC")

title <- "Works Railway, Morning Shift · line-marey-timetable · r · ggplot2 · anyplot.ai"
title_size <- max(8, round(12 * min(1, 67 / nchar(title))))

p <- ggplot(df, aes(x = .data[[TIME]], y = .data[[DISTANCE]], group = .data[[TRIP]],
                    color = .data[[DIRECTION]])) +
  geom_path(linewidth = 0.75, lineend = "round", linejoin = "round", na.rm = TRUE) +
  scale_color_manual(values = rep_len(IMPRINT_PALETTE, nlevels(df[[DIRECTION]]))) +
  scale_x_datetime(breaks = hour_breaks, labels = label_date("%H:%M", tz = "UTC"),
                   limits = range(hour_breaks), expand = expansion(mult = 0.01)) +
  scale_y_reverse(breaks = station_axis[[DISTANCE]], labels = station_axis[[STATION]],
                  expand = expansion(mult = 0.02),
                  sec.axis = dup_axis(name = DISTANCE, labels = label_number(accuracy = 0.1))) +
  guides(color = guide_legend(override.aes = list(linewidth = 2))) +
  labs(title = title, x = TIME, y = STATION, color = DIRECTION) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major   = element_line(color = GRID, linewidth = 0.3),
    panel.grid.minor   = element_blank(),
    axis.line          = element_line(color = INK_SOFT, linewidth = 0.3),
    axis.title         = element_text(color = INK, size = 10),
    axis.title.y.left  = element_text(margin = margin(r = 6)),
    axis.title.y.right = element_text(margin = margin(l = 6)),
    axis.text          = element_text(color = INK_SOFT, size = 8),
    plot.title         = element_text(color = INK, size = title_size, face = "bold",
                                      margin = margin(b = 4)),
    legend.position    = "top",
    legend.justification = "left",
    legend.background  = element_rect(fill = ELEVATED_BG, color = NA),
    legend.key.width   = unit(1.6, "lines"),
    legend.text        = element_text(color = INK_SOFT, size = 8),
    legend.title       = element_text(color = INK, size = 8),
    legend.margin      = margin(2, 6, 2, 6),
    plot.margin        = margin(10, 14, 8, 10)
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
