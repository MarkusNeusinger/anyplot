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

# Columns: set these to your table's column names
TASK       <- "Task"        # role: task
START      <- "Start"       # role: start
END        <- "End"         # role: end
GROUP      <- "Phase"       # role: group
DEPENDS_ON <- "Depends on"  # role: depends_on

# Data: replace this block with your own table, for example df <- read.csv("project.csv", check.names = FALSE)
df <- tibble::tibble(
  !!TASK  := c("Stakeholder Interviews", "Requirements Doc",
               "UI Wireframes", "System Architecture",
               "Frontend Development", "Backend Development",
               "API Integration", "Unit Testing", "UAT"),
  !!START := as.Date(c("2024-01-08", "2024-01-29",
                       "2024-02-19", "2024-02-19",
                       "2024-03-18", "2024-03-11",
                       "2024-04-15",
                       "2024-05-13", "2024-06-10")),
  !!END   := as.Date(c("2024-01-19", "2024-02-09",
                       "2024-03-08", "2024-03-01",
                       "2024-04-05", "2024-03-29",
                       "2024-05-03",
                       "2024-05-31", "2024-06-28")),
  !!GROUP := c("Requirements", "Requirements",
               "Design", "Design",
               "Development", "Development", "Development",
               "Testing", "Testing"),
  !!DEPENDS_ON := c("", "",
                    "Requirements Doc", "Requirements Doc",
                    "UI Wireframes", "System Architecture",
                    "Frontend Development;Backend Development",
                    "API Integration", "Unit Testing")
)

# Plot: reads only df and the constants above
n_task  <- nrow(df)
groups  <- unique(df[[GROUP]][!is.na(df[[GROUP]])])
grp     <- factor(df[[GROUP]], levels = groups)
n_rows  <- n_task + length(groups)

# Rows top to bottom: a header row above each group's tasks
task_row <- seq_len(n_task) + match(df[[GROUP]], groups)
tasks <- data.frame(
  label = paste0("  ", df[[TASK]]), grp = grp,
  x0 = df[[START]], x1 = df[[END]], y = n_rows + 1 - task_row
)
first_task <- match(groups, df[[GROUP]])
phases <- data.frame(
  label = toupper(groups), grp = factor(groups, levels = groups),
  x0 = as.Date(tapply(df[[START]], grp, min)),
  x1 = as.Date(tapply(df[[END]], grp, max)),
  y  = n_rows + 1 - (first_task + seq_along(groups) - 1)
)
rows <- rbind(phases, tasks)
rows <- rows[order(rows$y), ]

# Finish-to-start links from the depends_on column
dep_names <- lapply(strsplit(df[[DEPENDS_ON]], ";"), trimws)
links <- data.frame(
  from = match(unlist(dep_names), df[[TASK]]),
  to   = rep(seq_len(n_task), lengths(dep_names))
)

# Critical path: from the last finishing task back through the latest-ending predecessor
chain <- which.max(df[[END]])
repeat {
  preds <- setdiff(links$from[links$to == chain[length(chain)]], c(chain, NA))
  if (length(preds) == 0) break
  chain <- c(chain, preds[which.max(df[[END]][preds])])
}
links$critical <- paste(links$from, links$to) %in%
  paste(chain[-1], chain[-length(chain)])
links <- links[order(links$critical), ]

# Four points per link: out of the predecessor's end, down a gap, into the successor's start;
# links leaving the same predecessor get separate elbows
elbow <- 3 + 4 * (ave(seq_along(links$from), links$from, FUN = seq_along) - 1)
arrows_df <- do.call(rbind, lapply(seq_len(nrow(links)), function(i) {
  x_start <- df[[END]][links$from[i]]
  x_end   <- df[[START]][links$to[i]]
  y_start <- tasks$y[links$from[i]]
  y_end   <- tasks$y[links$to[i]]
  x_mid   <- x_start + elbow[i]
  data.frame(
    link = i, critical = links$critical[i],
    x = c(x_start, x_mid, x_mid, x_end), y = c(y_start, y_start, y_end, y_end)
  )
}))

p <- ggplot() +

  # Phase summary bars (wide, transparent: aggregate phase duration)
  geom_rect(
    data = phases,
    aes(xmin = x0, xmax = x1, ymin = y - 0.26, ymax = y + 0.26, fill = grp),
    alpha = 0.3
  ) +

  # Individual task bars
  geom_rect(
    data = tasks,
    aes(xmin = x0, xmax = x1, ymin = y - 0.38, ymax = y + 0.38, fill = grp),
    alpha = 0.88
  ) +

  # Dependency connectors, critical path emphasized
  geom_path(
    data = arrows_df,
    aes(x = x, y = y, group = link, colour = critical, linewidth = critical),
    arrow = arrow(length = unit(0.13, "cm"), type = "closed")
  ) +

  scale_colour_manual(values = c("FALSE" = INK_SOFT, "TRUE" = INK), guide = "none") +
  scale_linewidth_manual(values = c("FALSE" = 0.45, "TRUE" = 0.65), guide = "none") +
  scale_fill_manual(values = IMPRINT_PALETTE, name = GROUP) +
  scale_x_date(
    date_breaks = "1 month",
    labels      = scales::label_date_short(),
    expand      = expansion(mult = c(0.01, 0.02))
  ) +
  scale_y_continuous(
    breaks = rows$y,
    labels = rows$label,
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
