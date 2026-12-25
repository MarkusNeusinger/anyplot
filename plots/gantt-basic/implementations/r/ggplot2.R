#' anyplot.ai
#' gantt-basic: Basic Gantt Chart
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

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
# Pale gray swatch for the legend entry of the work still to come
PALE_GRAY <- "#CFCDC4"
STILL_TO_COME <- "Still to come"

# Columns: set these to your table's column names
TASK     <- "Task"   # role: task
START    <- "Start"  # role: start
END      <- "End"    # role: end
CATEGORY <- "Phase"  # role: category

# Current date marked by the dashed line
TODAY <- as.Date("2026-07-15")

# Data: replace this block with your own table, for example df <- read.csv("plan.csv", check.names = FALSE)
# Invented plan of a new neighborhood playground, in four phases.
set.seed(42)
df <- tibble::tibble(
  !!TASK     := c("Residents' survey", "Site visits and workshops", "Design brief",
                  "Concept design", "Detailed drawings", "Tender and contractor choice",
                  "Groundworks", "Equipment installation", "Surfacing and planting",
                  "Opening publicity", "Safety inspection", "Opening week"),
  !!START    := as.Date(c("2026-02-02", "2026-02-23", "2026-03-16",
                          "2026-03-23", "2026-04-20", "2026-05-18",
                          "2026-06-08", "2026-06-29", "2026-07-20",
                          "2026-06-22", "2026-08-03", "2026-08-24")),
  !!END      := as.Date(c("2026-03-06", "2026-03-20", "2026-04-03",
                          "2026-04-24", "2026-05-22", "2026-06-12",
                          "2026-07-03", "2026-07-31", "2026-08-07",
                          "2026-08-28", "2026-08-14", "2026-08-31")),
  !!CATEGORY := c(rep("Consultation", 3), rep("Design", 3),
                  rep("Building", 3), rep("Opening", 3))
)

# Plot: reads only df and the constants above
# Rows follow the data order (first task on top); phases keep project order.
df <- df |>
  mutate(
    !!CATEGORY := factor(.data[[CATEGORY]], levels = unique(.data[[CATEGORY]])),
    row = rev(seq_len(n()))
  )
n_tasks <- nrow(df)
BAR_HALF <- 0.31

# Each bar is split at the Today line: full color before it, half strength after.
# Flat rectangles end exactly on the start and end dates.
elapsed <- df |>
  filter(.data[[START]] < TODAY) |>
  mutate(seg_start = .data[[START]], seg_end = pmin(.data[[END]], TODAY))
upcoming <- df |>
  filter(.data[[END]] > TODAY) |>
  mutate(seg_start = pmax(.data[[START]], TODAY), seg_end = .data[[END]])

phases <- levels(df[[CATEGORY]])
fill_values <- c(rep_len(IMPRINT_PALETTE, length(phases)), PALE_GRAY)

p <- ggplot() +
  geom_rect(data = elapsed,
            aes(xmin = seg_start, xmax = seg_end,
                ymin = row - BAR_HALF, ymax = row + BAR_HALF,
                fill = .data[[CATEGORY]])) +
  geom_rect(data = upcoming,
            aes(xmin = seg_start, xmax = seg_end,
                ymin = row - BAR_HALF, ymax = row + BAR_HALF,
                fill = .data[[CATEGORY]]),
            alpha = 0.5, show.legend = FALSE) +
  # Legend-only layer: no row of it is drawn, it just gives "Still to come" its key
  geom_rect(data = tibble::tibble(seg_start = as.Date(NA), seg_end = as.Date(NA),
                                  row = NA_real_, key = STILL_TO_COME),
            aes(xmin = seg_start, xmax = seg_end, ymin = row, ymax = row, fill = key),
            na.rm = TRUE) +
  annotate("segment", x = TODAY, xend = TODAY, y = 0.4, yend = n_tasks + 0.5,
           color = INK_SOFT, linewidth = 0.6, linetype = "dashed") +
  annotate("text", x = TODAY, y = n_tasks + 1.0,
           label = "Today", color = INK, size = 3.2, fontface = "bold") +
  scale_fill_manual(values = fill_values, limits = c(phases, STILL_TO_COME)) +
  scale_x_date(date_labels = "%b %Y", date_breaks = "1 month",
               limits = c(as.Date("2026-02-01"), as.Date("2026-09-01")),
               expand = expansion(0)) +
  scale_y_continuous(breaks = df$row, labels = df[[TASK]],
                     limits = c(0.4, n_tasks + 1.4), expand = expansion(0)) +
  labs(
    title = "New Playground Plan · gantt-basic · r · ggplot2 · anyplot.ai",
    x = "Project timeline (2026)", y = NULL, fill = CATEGORY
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
