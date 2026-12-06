#' anyplot.ai
#' gantt-basic: Basic Gantt Chart
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-09-05

library(ggplot2)
library(dplyr)
library(ragg)
library(scales)

# --- Theme tokens -----------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.18)
# Imprint palette
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
TASK     <- "Task"        # role: task
START    <- "Start"       # role: start
END      <- "End"         # role: end
CATEGORY <- "Workstream"  # role: category

# Current date marked by the dashed line
TODAY <- as.Date("2026-04-10")

# Data: replace this block with your own table, for example df <- read.csv("plan.csv", check.names = FALSE)
# Product launch project plan: phases grouped by workstream, in project order.
set.seed(42)
df <- tibble::tibble(
  !!TASK     := c("Market research", "Stakeholder interviews", "Requirements spec",
                  "UX wireframes", "Visual design system", "Usability testing",
                  "Backend architecture", "API development", "Frontend build",
                  "Integration testing", "Beta rollout", "Marketing campaign",
                  "General availability"),
  !!START    := as.Date(c("2026-01-05", "2026-01-12", "2026-01-26",
                          "2026-02-09", "2026-02-23", "2026-03-16",
                          "2026-03-02", "2026-03-16", "2026-03-30",
                          "2026-05-04", "2026-05-18", "2026-05-25",
                          "2026-06-08")),
  !!END      := as.Date(c("2026-01-23", "2026-01-30", "2026-02-13",
                          "2026-03-06", "2026-03-20", "2026-03-27",
                          "2026-03-27", "2026-04-24", "2026-05-08",
                          "2026-05-22", "2026-06-05", "2026-06-19",
                          "2026-06-19")),
  !!CATEGORY := c(rep("Discovery", 3), rep("Design", 3),
                  rep("Engineering", 4), rep("Launch", 3))
)

# Plot: reads only df and the constants above
# Rows follow the data order (first task on top); workstreams keep project order
# so the legend mirrors the chart from top to bottom.
df <- df |>
  mutate(
    !!TASK     := factor(.data[[TASK]], levels = rev(unique(.data[[TASK]]))),
    !!CATEGORY := factor(.data[[CATEGORY]], levels = unique(.data[[CATEGORY]]))
  )
n_tasks <- nlevels(df[[TASK]])

# Progress-to-date shading: the full task duration renders faded, while the
# portion already elapsed (start -> min(end, today)) is overlaid at full
# opacity, so in-flight and completed work read as darker than upcoming work.
started <- df |>
  filter(.data[[START]] <= TODAY) |>
  mutate(progress_end = pmin(.data[[END]], TODAY))

p <- ggplot(df, aes(y = .data[[TASK]], x = .data[[START]], xend = .data[[END]],
                    color = .data[[CATEGORY]])) +
  geom_segment(aes(yend = .data[[TASK]]), linewidth = 7,
               lineend = "round", alpha = 0.35) +
  geom_segment(data = started,
               aes(xend = progress_end, yend = .data[[TASK]]),
               linewidth = 7, lineend = "round", alpha = 1,
               show.legend = FALSE) +
  geom_vline(xintercept = TODAY, color = INK_SOFT,
             linewidth = 0.6, linetype = "dashed") +
  annotate("text", x = TODAY, y = n_tasks + 0.9,
           label = "Today", color = INK_SOFT, size = 3, hjust = -0.15) +
  scale_color_manual(values = IMPRINT_PALETTE) +
  scale_x_date(date_labels = "%b %Y", date_breaks = "1 month",
               expand = expansion(mult = c(0.02, 0.08))) +
  scale_y_discrete(expand = expansion(add = c(0.6, 1.3))) +
  guides(color = guide_legend(override.aes = list(linewidth = 5, alpha = 1))) +
  labs(
    title = "Product Launch Plan · gantt-basic · r · ggplot2 · anyplot.ai",
    x = "Project Timeline", y = NULL, color = CATEGORY
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.x = element_line(color = GRID, linewidth = 0.25),
    panel.grid.major.y = element_blank(),
    panel.grid.minor  = element_blank(),
    axis.title        = element_text(color = INK, size = 10),
    axis.text.x       = element_text(color = INK_SOFT, size = 8),
    axis.text.y       = element_text(color = INK_SOFT, size = 8),
    axis.ticks        = element_blank(),
    plot.title        = element_text(color = INK, size = 12, face = "plain"),
    legend.position     = "top",
    legend.background   = element_rect(fill = PAGE_BG, color = NA),
    legend.text         = element_text(color = INK_SOFT, size = 8, margin = margin(l = 4, r = 14)),
    legend.title        = element_text(color = INK, size = 10, margin = margin(r = 10)),
    legend.key          = element_rect(fill = PAGE_BG, color = NA),
    legend.key.spacing.x = unit(0.4, "cm"),
    legend.margin       = margin(b = 6),
    plot.margin         = margin(12, 20, 8, 8)
  )

# --- Save -------------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)
