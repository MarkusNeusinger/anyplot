#' anyplot.ai
#' swimmer-clinical-timeline: Swimmer Plot for Clinical Trial Timelines
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(tibble)
library(ragg)

# Theme tokens (Imprint palette — theme-adaptive chrome)
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"
GRID_COLOR  <- if (THEME == "light") "#CCCAC2" else "#3D3D3A"

IMPRINT_PALETTE <- c(
  "#009E73", "#C475FD", "#4467A3", "#BD8233",
  "#AE3030", "#2ABCCD", "#954477", "#99B314"
)

# Constants
TICK_STEP <- 8  # weeks between x-axis ticks
ONGOING   <- "ongoing"  # event_type of a patient still on treatment at data cutoff
# Clinical event types: label, Imprint color (semantic: red = progression, amber = warning), shape
EVENT_LABELS <- c(
  partial_response    = "Partial Response",
  complete_response   = "Complete Response",
  progressive_disease = "Progressive Disease",
  adverse_event       = "Adverse Event"
)
EVENT_COLORS <- c(IMPRINT_PALETTE[3], IMPRINT_PALETTE[8], IMPRINT_PALETTE[5], "#DDCC77")
EVENT_SHAPES <- c(17L, 8L, 18L, 4L)  # triangle, star, diamond, cross

# Columns: set these to your table's column names
PATIENT    <- "Patient"                # role: patient_id
DURATION   <- "Time on Study (weeks)"  # role: duration
EVENT_TIME <- "Event time (weeks)"     # role: event_time
EVENT_TYPE <- "Event type"             # role: event_type
ARM        <- "Treatment Arm"          # role: group

# Data: replace this block with your own table, for example df <- read.csv("trial.csv", check.names = FALSE)
# Phase II oncology trial, 25 patients in two arms; one row per event, "ongoing" marks a patient
# still on treatment at data cutoff, a patient without events has one row with empty event columns
patients <- tibble::tibble(
  !!PATIENT  := sprintf("PT-%03d", 1:25),
  !!ARM      := c(
    "Arm A", "Arm A", "Arm B", "Arm A", "Arm A",
    "Arm B", "Arm A", "Arm B", "Arm A", "Arm B",
    "Arm A", "Arm B", "Arm A", "Arm B", "Arm A",
    "Arm B", "Arm A", "Arm B", "Arm A", "Arm B",
    "Arm A", "Arm B", "Arm A", "Arm B", "Arm B"
  ),
  !!DURATION := c(
    52, 48, 46, 44, 42,
    40, 38, 36, 34, 32,
    30, 28, 26, 24, 20,
    18, 16, 14, 12, 10,
     8,  8,  6,  6,  4
  ),
  ongoing    = c(
    TRUE,  FALSE, FALSE, TRUE,  FALSE,
    TRUE,  FALSE, FALSE, TRUE,  FALSE,
    FALSE, TRUE,  FALSE, FALSE, TRUE,
    FALSE, FALSE, FALSE, FALSE, FALSE,
    FALSE, FALSE, FALSE, FALSE, FALSE
  )
)

events <- tibble::tibble(
  !!PATIENT    := c(
    "PT-001", "PT-001", "PT-002", "PT-002",
    "PT-003", "PT-004", "PT-004",
    "PT-005", "PT-005", "PT-006", "PT-006",
    "PT-007", "PT-008", "PT-008",
    "PT-009", "PT-010", "PT-010",
    "PT-011", "PT-012",
    "PT-013", "PT-014", "PT-014",
    "PT-015", "PT-016", "PT-016",
    "PT-017", "PT-018", "PT-020"
  ),
  !!EVENT_TIME := c(
     8, 20,  6, 40,
    10,  8, 18,
    12, 34, 10, 22,
    30,  8, 28,
    10,  8, 24,
    14,  8,
    20,  6, 20,
     8, 10, 16,
     6, 12,  6
  ),
  !!EVENT_TYPE := c(
    "partial_response",    "complete_response",   "partial_response",    "progressive_disease",
    "partial_response",    "partial_response",    "complete_response",
    "partial_response",    "progressive_disease", "partial_response",    "adverse_event",
    "progressive_disease", "partial_response",    "progressive_disease",
    "partial_response",    "partial_response",    "progressive_disease",
    "adverse_event",       "partial_response",
    "progressive_disease", "partial_response",    "progressive_disease",
    "partial_response",    "adverse_event",       "progressive_disease",
    "partial_response",    "progressive_disease", "adverse_event"
  )
)

ongoing_rows <- patients %>%
  filter(ongoing) %>%
  mutate(
    !!EVENT_TIME := .data[[DURATION]],
    !!EVENT_TYPE := ONGOING
  )

df <- patients %>%
  left_join(events, by = PATIENT) %>%
  bind_rows(ongoing_rows) %>%
  select(-ongoing) %>%
  arrange(.data[[PATIENT]], .data[[EVENT_TIME]])

# Plot: reads only df and the constants above
# One row per patient, longest bar first (top row after coord_flip)
patient_rows <- df %>%
  group_by(.data[[PATIENT]]) %>%
  summarise(
    !!ARM      := first(.data[[ARM]]),
    !!DURATION := suppressWarnings(max(.data[[DURATION]], na.rm = TRUE)),
    .groups = "drop"
  ) %>%
  filter(is.finite(.data[[DURATION]])) %>%
  arrange(desc(.data[[DURATION]]), .data[[PATIENT]]) %>%
  mutate(
    !!PATIENT := factor(.data[[PATIENT]], levels = rev(.data[[PATIENT]])),
    !!ARM     := factor(.data[[ARM]], levels = unique(df[[ARM]]))
  )

event_rows <- df %>%
  filter(.data[[EVENT_TYPE]] %in% names(EVENT_LABELS)) %>%
  mutate(
    !!PATIENT    := factor(.data[[PATIENT]], levels = levels(patient_rows[[PATIENT]])),
    !!EVENT_TYPE := factor(EVENT_LABELS[.data[[EVENT_TYPE]]], levels = EVENT_LABELS)
  )

ongoing_marks <- df %>%
  filter(.data[[EVENT_TYPE]] %in% ONGOING) %>%
  mutate(!!PATIENT := factor(.data[[PATIENT]], levels = levels(patient_rows[[PATIENT]])))

x_max     <- max(df[[DURATION]], na.rm = TRUE)
arrow_len <- x_max * 0.04

p <- ggplot() +
  # Treatment duration bars, colored by arm
  geom_col(
    data  = patient_rows,
    aes(x = .data[[PATIENT]], y = .data[[DURATION]], fill = .data[[ARM]]),
    width = 0.65,
    alpha = 0.82
  ) +
  # Clinical event markers at their event time
  geom_point(
    data = event_rows,
    aes(x = .data[[PATIENT]], y = .data[[EVENT_TIME]],
        shape = .data[[EVENT_TYPE]], color = .data[[EVENT_TYPE]]),
    size   = 3.5,
    stroke = 1
  ) +
  # Arrows for patients still on treatment at data cutoff
  geom_segment(
    data      = ongoing_marks,
    aes(x = .data[[PATIENT]], xend = .data[[PATIENT]],
        y = .data[[EVENT_TIME]], yend = .data[[EVENT_TIME]] + arrow_len),
    arrow     = arrow(length = unit(0.13, "cm"), type = "closed"),
    color     = INK,
    linewidth = 0.7
  ) +
  coord_flip(clip = "off") +
  scale_x_discrete(expand = expansion(add = c(0.6, 0.4))) +
  scale_fill_manual(values = IMPRINT_PALETTE, name = ARM) +
  scale_shape_manual(values = setNames(EVENT_SHAPES, EVENT_LABELS), name = "Clinical Event") +
  scale_color_manual(values = setNames(EVENT_COLORS, EVENT_LABELS), name = "Clinical Event") +
  guides(fill = guide_legend(order = 1), shape = guide_legend(order = 2), color = guide_legend(order = 2)) +
  scale_y_continuous(
    limits = c(0, x_max * 1.08),
    breaks = seq(0, x_max, by = TICK_STEP),
    expand = c(0, 0)
  ) +
  labs(
    title   = "swimmer-clinical-timeline · r · ggplot2 · anyplot.ai",
    x       = NULL,
    y       = DURATION,
    caption = "Arrow: patient still on study at data cutoff"
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG,     color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG,     color = NA),
    panel.grid.major.x = element_line(color = GRID_COLOR, linewidth = 0.25, linetype = "dotted"),
    panel.grid.major.y = element_blank(),
    panel.grid.minor   = element_blank(),
    axis.title.x       = element_text(color = INK,        size = 10),
    axis.text.x        = element_text(color = INK_SOFT,   size = 8),
    axis.text.y        = element_text(color = INK_SOFT,   size = 8),
    plot.title         = element_text(color = INK,        size = 12,
                                      margin = margin(b = 8)),
    plot.caption       = element_text(color = INK_MUTED,  size = 8,
                                      hjust = 0, margin = margin(t = 6)),
    legend.background  = element_rect(fill = ELEVATED_BG, color = INK_SOFT,
                                      linewidth = 0.3),
    legend.text        = element_text(color = INK_SOFT,   size = 8),
    legend.title       = element_text(color = INK,        size = 9),
    legend.key         = element_rect(fill = ELEVATED_BG, color = NA),
    legend.position    = "right",
    legend.margin      = margin(6, 8, 6, 8),
    plot.margin        = margin(15, 15, 10, 10)
  )

# Save (ragg device — no Cairo dependency)
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)
