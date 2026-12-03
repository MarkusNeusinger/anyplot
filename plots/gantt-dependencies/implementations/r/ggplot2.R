#' anyplot.ai
#' gantt-dependencies: Gantt Chart with Dependencies
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-03

library(ggplot2)
library(scales)
library(ragg)

# --- Theme tokens ---
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"

IMPRINT_PALETTE <- c(
  "#009E73", "#C475FD", "#4467A3", "#BD8233",
  "#AE3030", "#2ABCCD", "#954477", "#99B314"
)

PHASE_COLORS <- c(
  "Requirements" = IMPRINT_PALETTE[1],
  "Design"       = IMPRINT_PALETTE[2],
  "Development"  = IMPRINT_PALETTE[3],
  "Testing"      = IMPRINT_PALETTE[4]
)

# --- Data ---
# Software development project: tasks with y positions (top = high y)
tasks <- data.frame(
  task_id = 1:9,
  label   = c("Stakeholder Interviews", "Requirements Doc",
              "UI Wireframes", "System Architecture",
              "Frontend Development", "Backend Development",
              "API Integration", "Unit Testing", "UAT"),
  phase   = c("Requirements", "Requirements",
              "Design", "Design",
              "Development", "Development", "Development",
              "Testing", "Testing"),
  start   = as.Date(c("2024-01-08", "2024-01-29",
                      "2024-02-19", "2024-02-19",
                      "2024-03-18", "2024-03-11",
                      "2024-04-15",
                      "2024-05-13", "2024-06-10")),
  end     = as.Date(c("2024-01-19", "2024-02-09",
                      "2024-03-08", "2024-03-01",
                      "2024-04-05", "2024-03-29",
                      "2024-05-03",
                      "2024-05-31", "2024-06-28")),
  y_pos   = c(12, 11, 9, 8, 6, 5, 4, 2, 1),
  stringsAsFactors = FALSE
)

# Phase aggregate bars (span earliest start to latest end per phase)
phases <- data.frame(
  label = c("Requirements", "Design", "Development", "Testing"),
  phase = c("Requirements", "Design", "Development", "Testing"),
  start = as.Date(c("2024-01-08", "2024-02-19", "2024-03-11", "2024-05-13")),
  end   = as.Date(c("2024-02-09", "2024-03-08", "2024-05-03", "2024-06-28")),
  y_pos = c(13, 10, 7, 3),
  stringsAsFactors = FALSE
)

# Y-axis breaks: all 13 rows (phases uppercase, tasks indented)
all_y_pos <- c(phases$y_pos, tasks$y_pos)
all_y_lab <- c(toupper(phases$label), paste0("  ", tasks$label))
y_ord     <- order(all_y_pos)
all_y_pos <- all_y_pos[y_ord]
all_y_lab <- all_y_lab[y_ord]

# Dependencies: finish-to-start (from task_id -> to task_id)
dep_from <- c(2, 2, 3, 4, 5, 6, 7, 8)
dep_to   <- c(3, 4, 5, 6, 7, 7, 8, 9)
# Critical path: Requirements Doc -> UI Wireframes -> Frontend -> API -> Unit Testing -> UAT
is_critical <- c(TRUE, FALSE, TRUE, FALSE, TRUE, FALSE, TRUE, TRUE)

# Build one 4-point L-shaped path per link (the two links leaving Requirements Doc get separate elbows)
offset_days <- c(3, 7, 3, 3, 3, 3, 3, 3)
links <- do.call(rbind, lapply(seq_along(dep_from), function(i) {
  from_row <- tasks[tasks$task_id == dep_from[i], ]
  to_row   <- tasks[tasks$task_id == dep_to[i], ]
  mx <- from_row$end + offset_days[i]
  data.frame(
    link = i,
    x    = c(from_row$end, mx, mx, to_row$start),
    y    = c(from_row$y_pos, from_row$y_pos, to_row$y_pos, to_row$y_pos),
    path = if (is_critical[i]) "Critical path" else "Other link"
  )
}))

# --- Plot ---
p <- ggplot() +

  # Phase summary bars (wide, transparent — show aggregate phase duration)
  geom_rect(
    data = phases,
    aes(xmin = start, xmax = end,
        ymin = y_pos - 0.26, ymax = y_pos + 0.26,
        fill = phase),
    alpha = 0.3
  ) +

  # Individual task bars
  geom_rect(
    data = tasks,
    aes(xmin = start, xmax = end,
        ymin = y_pos - 0.38, ymax = y_pos + 0.38,
        fill = phase),
    alpha = 0.88
  ) +

  # Dependency connectors: one path per link, critical path emphasised
  geom_path(
    data = links,
    aes(x = x, y = y, group = link, colour = path, linewidth = path),
    arrow = arrow(length = unit(0.13, "cm"), type = "closed"),
    show.legend = FALSE
  ) +
  scale_colour_manual(values = c("Critical path" = INK, "Other link" = INK_SOFT)) +
  scale_linewidth_manual(values = c("Critical path" = 0.65, "Other link" = 0.45)) +

  scale_fill_manual(values = PHASE_COLORS, name = "Phase", breaks = names(PHASE_COLORS)) +
  scale_x_date(
    date_breaks = "1 month",
    labels      = scales::label_date_short(),
    expand      = expansion(mult = c(0.01, 0.02))
  ) +
  scale_y_continuous(
    breaks = all_y_pos,
    labels = all_y_lab,
    expand = expansion(add = c(0.6, 0.6))
  ) +
  labs(
    title    = "gantt-dependencies · r · ggplot2 · anyplot.ai",
    subtitle = "Arrows: finish-to-start dependencies; bold = critical path",
    x        = NULL,
    y        = NULL
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.x = element_line(color = INK_SOFT, linewidth = 0.18,
                                      linetype = "dotted"),
    panel.grid.major.y = element_blank(),
    panel.grid.minor   = element_blank(),
    axis.text.x        = element_text(color = INK_SOFT, size = 8),
    axis.text.y        = element_text(color = INK_SOFT, size = 8, hjust = 1),
    axis.ticks.x       = element_line(color = INK_SOFT),
    axis.ticks.y       = element_blank(),
    axis.line.x        = element_line(color = INK_SOFT),
    plot.title         = element_text(color = INK, size = 12, face = "bold",
                                      margin = margin(b = 3)),
    plot.subtitle      = element_text(color = INK_MUTED, size = 8,
                                      margin = margin(b = 10)),
    legend.background  = element_rect(fill = ELEVATED_BG, color = NA),
    legend.text        = element_text(color = INK_SOFT, size = 8),
    legend.title       = element_text(color = INK, size = 9),
    legend.position    = "bottom",
    legend.direction   = "horizontal",
    legend.key.size    = unit(0.4, "cm"),
    plot.margin        = margin(t = 10, r = 15, b = 5, l = 5)
  )

# --- Save ---
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)
