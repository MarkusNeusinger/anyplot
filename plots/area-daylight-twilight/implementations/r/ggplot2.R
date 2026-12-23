#' anyplot.ai
#' area-daylight-twilight: Daylight and Twilight Chart over the Year
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 88/100 | Created: 2026-12-23

library(ggplot2)
library(dplyr)
library(tidyr)
library(scales)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint sequential ramp, fields stops: the bands fill the whole panel
SEQ_FIELDS <- if (THEME == "light") {
  list(colours = c("#66E2B2", "#009E73", "#024582", "#351E45"), values = c(0, 0.369, 0.803, 1))
} else {
  list(colours = c("#404C02", "#009E73", "#CDD9FF"), values = c(0, 0.487, 1))
}

# Constants
DAY_HOURS <- 24  # the y-axis spans one full clock day
BANDS <- c("Night", "Astronomical twilight", "Nautical twilight", "Civil twilight", "Daylight")

# Place: set these to the place your table describes
PLACE     <- "Port of Hamburg (53.54° N, 9.97° E)"
TIME_ZONE <- "Europe/Berlin"

# Columns: set these to your table's column names
DATE         <- "Date"               # role: date
ASTRO_DAWN   <- "Astronomical dawn"  # role: astronomical_dawn
NAUTICAL_DAWN <- "Nautical dawn"     # role: nautical_dawn
CIVIL_DAWN   <- "Civil dawn"         # role: civil_dawn
SUNRISE      <- "Sunrise"            # role: sunrise
SUNSET       <- "Sunset"             # role: sunset
CIVIL_DUSK   <- "Civil dusk"         # role: civil_dusk
NAUTICAL_DUSK <- "Nautical dusk"     # role: nautical_dusk
ASTRO_DUSK   <- "Astronomical dusk"  # role: astronomical_dusk

# Data: replace this block with your own table, for example df <- read.csv("sun_times.csv", check.names = FALSE)
# Times are local clock times "HH:MM", computed with the NOAA solar position equations
latitude  <- 53.54
longitude <- 9.97
days      <- seq(as.Date("2025-01-01"), as.Date("2025-12-31"), by = "day")
solar_event <- function(depression, evening) {
  gamma   <- 2 * pi / 365 * (as.numeric(format(days, "%j")) - 1 + ifelse(evening, 0.25, -0.25))
  eq_time <- 229.18 * (0.000075 + 0.001868 * cos(gamma) - 0.032077 * sin(gamma) -
                       0.014615 * cos(2 * gamma) - 0.040849 * sin(2 * gamma))
  decl    <- 0.006918 - 0.399912 * cos(gamma) + 0.070257 * sin(gamma) - 0.006758 * cos(2 * gamma) +
             0.000907 * sin(2 * gamma) - 0.002697 * cos(3 * gamma) + 0.00148 * sin(3 * gamma)
  phi     <- latitude * pi / 180
  cos_ha  <- (sin(-depression * pi / 180) - sin(phi) * sin(decl)) / (cos(phi) * cos(decl))
  ha      <- ifelse(abs(cos_ha) <= 1, acos(pmin(pmax(cos_ha, -1), 1)) * 180 / pi, NA)
  minutes <- 720 - 4 * (longitude + if (evening) -ha else ha) - eq_time
  utc     <- as.POSIXct(format(days), tz = "UTC") + minutes * 60
  ifelse(is.na(ha), NA_character_, format(utc, "%H:%M", tz = TIME_ZONE))
}
df <- tibble::tibble(
  !!DATE          := days,
  !!ASTRO_DAWN    := solar_event(18, FALSE),
  !!NAUTICAL_DAWN := solar_event(12, FALSE),
  !!CIVIL_DAWN    := solar_event(6, FALSE),
  !!SUNRISE       := solar_event(0.833, FALSE),
  !!SUNSET        := solar_event(0.833, TRUE),
  !!CIVIL_DUSK    := solar_event(6, TRUE),
  !!NAUTICAL_DUSK := solar_event(12, TRUE),
  !!ASTRO_DUSK    := solar_event(18, TRUE)
)

# Plot: reads only df and the constants above
# Each event moves the sky from one band to the next; levels index BANDS (1 = night, 5 = daylight)
events <- tibble::tibble(
  column = c(ASTRO_DAWN, NAUTICAL_DAWN, CIVIL_DAWN, SUNRISE, SUNSET, CIVIL_DUSK, NAUTICAL_DUSK, ASTRO_DUSK),
  from   = c(1, 2, 3, 4, 5, 4, 3, 2),
  to     = c(2, 3, 4, 5, 4, 3, 2, 1),
  dusk   = c(FALSE, FALSE, FALSE, FALSE, TRUE, TRUE, TRUE, TRUE)
)
clock_hours <- function(x) {
  parts <- strsplit(as.character(x), ":", fixed = TRUE)
  vapply(parts, \(p) if (length(p) < 2 || anyNA(p)) NA_real_ else as.numeric(p[1]) + as.numeric(p[2]) / 60, 0)
}

# One timeline over the year: a dusk before noon on the clock falls after midnight, on the next date
timeline <- df |>
  mutate(day = as.numeric(as.Date(.data[[DATE]]))) |>
  pivot_longer(all_of(events$column), names_to = "column", values_to = "clock") |>
  mutate(hours = clock_hours(clock)) |>
  filter(!is.na(hours)) |>
  inner_join(events, by = "column") |>
  mutate(time = day + (hours + if_else(dusk & hours < DAY_HOURS / 2, DAY_HOURS, 0)) / DAY_HOURS) |>
  arrange(time)

first_day <- floor(min(timeline$time))
last_day  <- floor(max(as.numeric(as.Date(df[[DATE]])), na.rm = TRUE)) + 1
intervals <- tibble::tibble(
  start = c(first_day, timeline$time),
  end   = c(timeline$time, last_day),
  level = c(timeline$from[1], timeline$to)
) |>
  filter(end > start, start < last_day)

# Split every interval at midnight into one rectangle per date: a band that runs past 00:00 continues at the bottom
bands <- intervals |>
  mutate(day = Map(seq, floor(start), ceiling(end) - 1)) |>
  unnest(day) |>
  filter(day < last_day) |>
  mutate(
    xmin = as.Date(day),
    xmax = as.Date(day + 1),
    ymin = (pmax(start, day) - day) * DAY_HOURS,
    ymax = (pmin(end, day + 1) - day) * DAY_HOURS,
    band = factor(BANDS[level], levels = BANDS)
  ) |>
  filter(ymax > ymin)

# Ordered bands as steps of the sequential ramp: night at its dark end, daylight at its light end
ramp_steps  <- gradient_n_pal(SEQ_FIELDS$colours, SEQ_FIELDS$values)(seq(0, 1, length.out = length(BANDS)))
band_colors <- setNames(if (THEME == "light") rev(ramp_steps) else ramp_steps, BANDS)

plot_title <- sprintf("%s, %s · area-daylight-twilight · r · ggplot2 · anyplot.ai", PLACE, TIME_ZONE)
title_size <- max(8, round(12 * min(1, 67 / nchar(plot_title))))

p <- ggplot(bands) +
  geom_rect(
    aes(xmin = xmin, xmax = xmax, ymin = ymin, ymax = ymax, fill = band),
    colour = NA
  ) +
  scale_fill_manual(values = band_colors, breaks = rev(BANDS), drop = FALSE) +
  scale_x_date(
    breaks = \(lims) seq(as.Date(cut(lims[1], "month")), lims[2], by = "month") + 14,
    date_labels = "%b", expand = c(0, 0)
  ) +
  scale_y_continuous(
    limits = c(0, DAY_HOURS), breaks = seq(0, DAY_HOURS, by = 1), expand = c(0, 0),
    labels = \(h) ifelse(h %% 2 == 0, sprintf("%02d:00", as.integer(h)), "")
  ) +
  labs(
    title = plot_title,
    x = sprintf("%s (%s)", DATE, format(as.Date(min(df[[DATE]], na.rm = TRUE)), "%Y")),
    y = sprintf("Local clock time (%s)", TIME_ZONE),
    fill = NULL
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid        = element_blank(),
    axis.title        = element_text(color = INK, size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    axis.ticks.y      = element_line(color = INK_SOFT, linewidth = 0.3),
    axis.ticks.length = unit(2, "pt"),
    plot.title        = element_text(color = INK, size = title_size, face = "bold"),
    legend.background = element_rect(fill = ELEVATED_BG, color = NA),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.key.height = unit(14, "pt"),
    legend.key.width  = unit(10, "pt"),
    legend.position   = "right",
    legend.margin     = margin(6, 8, 6, 6),
    plot.margin       = margin(10, 12, 8, 8)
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
