#' anyplot.ai
#' timetable-weekly: Weekly Timetable with Event Blocks
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Created: 2026-12-22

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

# Imprint palette: all eight positions, one per category in order of appearance
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
WEEKDAYS    <- c("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
COL_GAP     <- 0.03   # share of a column left empty at each side
LANE_GAP    <- 0.012  # gap between side-by-side blocks, in column units
LINE_H_FRAC <- 0.028 # height of one text line as a share of the time span
PANEL_CHARS <- 112    # bold block-title characters that fit across the panel, keeping ~1 mm clear of the outline
TEXT_BLOCK  <- 2.5    # block title and time-range size (mm)

# Time of day in hours from a date-time, an "HH:MM" text or a number of hours
to_hours <- function(x) {
  if (inherits(x, "POSIXt")) return(as.numeric(format(x, "%H")) + as.numeric(format(x, "%M")) / 60)
  if (is.numeric(x)) return(x)
  parts <- strsplit(as.character(x), ":", fixed = TRUE)
  vapply(parts, \(p) if (length(p) < 2) NA_real_ else as.numeric(p[1]) + as.numeric(p[2]) / 60, numeric(1))
}
duration_hours <- function(start, end) {
  if (inherits(start, "POSIXt")) return(as.numeric(difftime(end, start, units = "hours")))
  to_hours(end) - to_hours(start)
}
fmt_hm <- function(h) {
  m <- round(h * 60)
  sprintf("%02d:%02d", (m %/% 60) %% 24, m %% 60)
}
# Wrap a title to w characters per line, hyphenating words longer than a line
wrap_label <- function(txt, w) {
  words <- strsplit(txt, " ", fixed = TRUE)[[1]]
  pieces <- character(0)
  for (wd in words) {
    while (nchar(wd) > w) {
      k <- max(2, min(w - 1, nchar(wd) - 3))  # leave at least three letters after the break
      pieces <- c(pieces, paste0(substr(wd, 1, k), "-"))
      wd <- substring(wd, k + 1)
    }
    pieces <- c(pieces, wd)
  }
  words <- pieces
  paste(strwrap(paste(words, collapse = " "), width = w + 1), collapse = "\n")
}
cluster_id <- function(start, end) {
  o <- order(start, end)
  prev_end <- c(-Inf, cummax(end[o])[-length(o)])
  id <- integer(length(o))
  id[o] <- cumsum(start[o] >= prev_end)
  id
}
assign_lanes <- function(start, end) {
  lane <- integer(length(start))
  lane_end <- numeric(0)
  for (i in order(start, end)) {
    free <- which(lane_end <= start[i])
    k <- if (length(free) > 0) free[1] else length(lane_end) + 1
    lane_end[k] <- end[i]
    lane[i] <- k
  }
  lane
}

# Columns: set these to your table's column names
DAY      <- "Day"           # role: day
START    <- "Start"         # role: start
END      <- "End"           # role: end
TITLE    <- "Session"       # role: title
CATEGORY <- "Session type"  # role: category

# Data: replace this block with your own table, for example df <- read.csv("program.csv", check.names = FALSE)
program <- tibble::tribble(
  ~day,        ~start,  ~end,    ~title,               ~category,
  "Monday",    "07:00", "08:00", "Early Boulder",      "Training",
  "Monday",    "17:00", "18:30", "Intro to Ropes",     "Course",
  "Monday",    "17:30", "19:00", "Power Circuit",      "Training",
  "Monday",    "19:00", "20:00", "Yoga for Climbers",  "Fitness",
  "Tuesday",   "09:00", "10:30", "Parent & Toddler",   "Kids",
  "Tuesday",   "16:00", "17:30", "Youth Squad",        "Kids",
  "Tuesday",   "18:00", "20:00", "Lead Course",        "Course",
  "Tuesday",   "20:00", "21:30", "Route Setting Night", "Community",
  "Wednesday", "07:00", "08:00", "Early Boulder",      "Training",
  "Wednesday", "12:00", "13:00", "Mobility Flow",      "Fitness",
  "Wednesday", "17:00", "18:30", "Youth Squad",        "Kids",
  "Wednesday", "18:00", "19:30", "Technique Clinic",   "Course",
  "Wednesday", "18:30", "19:30", "Core Blast",         "Fitness",
  "Thursday",  "10:00", "11:30", "Belay Check",        "Course",
  "Thursday",  "17:00", "18:00", "Kids Club",          "Kids",
  "Thursday",  "18:00", "19:30", "Power Circuit",      "Training",
  "Thursday",  "19:30", "21:00", "Climbing Film Night", "Community",
  "Friday",    "07:00", "08:00", "Early Boulder",      "Training",
  "Friday",    "16:00", "17:30", "Kids Club",          "Kids",
  "Friday",    "18:00", "19:00", "Yoga for Climbers",  "Fitness",
  "Friday",    "19:00", "22:00", "Bouldering Social",  "Community",
  "Saturday",  "08:00", "16:00", "Crag Trip",          "Community",
  "Saturday",  "09:00", "10:30", "Kids Taster",        "Kids",
  "Saturday",  "10:30", "12:30", "Lead Course",       "Course",
  "Saturday",  "14:00", "15:30", "Birthday Party",     "Kids",
  "Saturday",  "18:00", "21:00", "Boulder Comp",       "Community",
  "Sunday",    "09:00", "10:00", "Mobility Flow",      "Fitness",
  "Sunday",    "10:00", "12:00", "Family Climb",       "Kids",
  "Sunday",    "13:00", "14:30", "Technique Clinic",   "Course",
  "Sunday",    "15:00", "16:00", "Stretch & Recover",  "Fitness"
)
week_dates <- setNames(as.character(as.Date("2026-06-01") + 0:6), WEEKDAYS)
df <- tibble::tibble(
  !!DAY      := program$day,
  !!START    := as.POSIXct(paste(week_dates[program$day], program$start), tz = "UTC"),
  !!END      := as.POSIXct(paste(week_dates[program$day], program$end), tz = "UTC"),
  !!TITLE    := program$title,
  !!CATEGORY := program$category
)

# Plot: reads only df and the constants above
day_values <- unique(na.omit(as.character(df[[DAY]])))
day_levels <- c(intersect(WEEKDAYS, day_values), setdiff(day_values, WEEKDAYS))
cat_values <- unique(na.omit(as.character(df[[CATEGORY]])))

blocks <- df |>
  mutate(
    day_f = factor(as.character(.data[[DAY]]), levels = day_levels),
    !!CATEGORY := factor(as.character(.data[[CATEGORY]]), levels = cat_values),
    s = to_hours(.data[[START]]),
    e = s + duration_hours(.data[[START]], .data[[END]]),
    title_txt = ifelse(is.na(.data[[TITLE]]), "", as.character(.data[[TITLE]]))
  ) |>
  filter(!is.na(day_f), !is.na(s), !is.na(e), e > s) |>
  group_by(day_f) |>
  mutate(cluster = cluster_id(s, e)) |>
  group_by(day_f, cluster) |>
  mutate(lane = assign_lanes(s, e), n_lanes = max(lane)) |>
  ungroup()

y_lo   <- floor(min(blocks$s))
y_hi   <- ceiling(max(blocks$e))
span   <- y_hi - y_lo
line_h <- LINE_H_FRAC * span
pad    <- 0.15 * line_h
n_days <- length(day_levels)
inner  <- 1 - 2 * COL_GAP

blocks <- blocks |>
  mutate(
    x_col = as.integer(day_f),
    width = inner / n_lanes,
    xmin  = x_col - 0.5 + COL_GAP + (lane - 1) * width + LANE_GAP / 2,
    xmax  = xmin + width - LANE_GAP,
    chars = pmax(floor(PANEL_CHARS / n_days * width), 4),
    label = mapply(wrap_label, title_txt, chars, USE.NAMES = FALSE),
    n_lines   = nchar(gsub("[^\n]", "", label)) + 1,
    time_one  = paste(fmt_hm(s), "–", fmt_hm(e)),
    two_line  = n_lanes > 1 | nchar(time_one) > chars + 2,
    time_txt  = ifelse(two_line, paste0(fmt_hm(s), " –\n", fmt_hm(e)), time_one),
    show_time = (e - s) >= (n_lines + 1 + two_line) * line_h + 2 * pad,
    text_x    = xmin + 0.04 * width,
    title_y   = s + pad,
    time_y    = s + pad + n_lines * line_h
  )

hour_breaks   <- seq(y_lo, y_hi, by = 1)
plot_title    <- "Climbing Gym Weekly Program · timetable-weekly · r · ggplot2 · anyplot.ai"
title_size    <- max(8, round(12 * min(1, 67 / nchar(plot_title))))
column_breaks <- seq(0.5, n_days + 0.5, by = 1)

p <- ggplot(blocks) +
  geom_vline(xintercept = column_breaks, color = GRID, linewidth = 0.3) +
  geom_rect(
    aes(xmin = xmin, xmax = xmax, ymin = s, ymax = e, fill = .data[[CATEGORY]], colour = .data[[CATEGORY]]),
    alpha = 0.32, linewidth = 0.45
  ) +
  geom_text(
    aes(x = text_x, y = title_y, label = label),
    hjust = 0, vjust = 1, size = TEXT_BLOCK, fontface = "bold", lineheight = 0.85, color = INK
  ) +
  geom_text(
    data = filter(blocks, show_time),
    aes(x = text_x, y = time_y, label = time_txt),
    hjust = 0, vjust = 1, size = TEXT_BLOCK, lineheight = 0.85, color = INK_SOFT
  ) +
  scale_fill_manual(values = rep_len(IMPRINT_PALETTE, length(cat_values)), aesthetics = c("fill", "colour"), name = CATEGORY, drop = FALSE) +
  scale_x_continuous(
    breaks = seq_len(n_days), labels = day_levels, position = "top",
    limits = c(0.5, n_days + 0.5), expand = c(0, 0)
  ) +
  scale_y_reverse(
    breaks = hour_breaks, labels = fmt_hm(hour_breaks),
    limits = c(y_hi, y_lo), expand = c(0, 0)
  ) +
  labs(title = plot_title, x = NULL, y = "Time of day") +
  guides(fill = guide_legend(nrow = 1)) +
  theme_minimal(base_size = 8) +
  theme(
    text               = element_text(size = 7, color = INK),
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.y = element_line(color = GRID, linewidth = 0.3),
    panel.grid.major.x = element_blank(),
    panel.grid.minor   = element_blank(),
    axis.title.y       = element_text(color = INK, size = 10, margin = margin(r = 6)),
    axis.text.y        = element_text(color = INK_SOFT, size = 8),
    axis.text.x.top    = element_text(color = INK, size = 9, face = "bold", vjust = 0, margin = margin(b = 4)),
    plot.title         = element_text(color = INK, size = title_size, face = "bold", margin = margin(b = 8)),
    legend.position    = "bottom",
    legend.background  = element_rect(fill = ELEVATED_BG, color = NA),
    legend.title       = element_text(color = INK, size = 10),
    legend.text        = element_text(color = INK_SOFT, size = 8),
    legend.key.size    = unit(0.16, "in"),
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
