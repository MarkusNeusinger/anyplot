#' anyplot.ai
#' network-bipartite: Bipartite Network Graph
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-09-05

library(ggplot2)
library(dplyr)
library(tidyr)
library(ragg)

# --- Theme tokens ------------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
SOURCE <- "Student"          # role: source
TARGET <- "Course"           # role: target
WEIGHT <- "Attendance rate"  # role: weight

# Data: replace this block with your own edge list, for example df <- read.csv("enrollment.csv", check.names = FALSE)
# Student-course enrollment: which students registered in which courses,
# with attendance rate as the edge weight.
set.seed(42)
students <- sprintf("Student %02d", 1:16)
courses <- c("Calculus I", "Linear Algebra", "Data Structures", "Organic Chemistry",
             "Cell Biology", "Macroeconomics", "Art History", "Statistics",
             "Physics I", "World History")

df <- bind_rows(lapply(students, function(s) {
  chosen <- sample(courses, sample(3:5, 1))
  tibble::tibble(
    !!SOURCE := s,
    !!TARGET := chosen,
    !!WEIGHT := round(runif(length(chosen), 0.5, 1.0), 2)
  )
}))

# Plot: reads only df and the constants above
# Two fixed columns, nodes ordered by degree so hubs cluster near the top.
SET_SOURCE <- paste0(SOURCE, "s")
SET_TARGET <- paste0(TARGET, "s")

students_pos <- df %>%
  count(node = .data[[SOURCE]], name = "degree") %>%
  arrange(desc(degree), node) %>%
  mutate(x = 0, y = seq(1, 0, length.out = n()), set = SET_SOURCE)

courses_pos <- df %>%
  count(node = .data[[TARGET]], name = "degree") %>%
  arrange(desc(degree), node) %>%
  mutate(x = 1, y = seq(1, 0, length.out = n()), set = SET_TARGET)

nodes <- bind_rows(students_pos, courses_pos)

edge_coords <- df %>%
  left_join(select(students_pos, node, x_start = x, y_start = y), by = setNames("node", SOURCE)) %>%
  left_join(select(courses_pos, node, x_end = x, y_end = y), by = setNames("node", TARGET))

set_colors <- c(IMPRINT_PALETTE[1], IMPRINT_PALETTE[2])
names(set_colors) <- c(SET_SOURCE, SET_TARGET)

p <- ggplot() +
  geom_curve(
    data = edge_coords,
    aes(x = x_start, y = y_start, xend = x_end, yend = y_end, alpha = .data[[WEIGHT]]),
    color = INK_MUTED, linewidth = 0.35, curvature = 0.25, ncp = 8
  ) +
  geom_point(data = nodes, aes(x = x, y = y, size = degree, color = set)) +
  geom_text(
    data = students_pos, aes(x = x, y = y, label = node),
    hjust = 1, nudge_x = -0.04, size = 3.1, color = INK
  ) +
  geom_text(
    data = courses_pos, aes(x = x, y = y, label = node),
    hjust = 0, nudge_x = 0.04, size = 3.1, color = INK
  ) +
  scale_color_manual(values = set_colors, name = NULL) +
  scale_size_continuous(range = c(3, 9), guide = "none") +
  scale_alpha_continuous(range = c(0.12, 0.75), guide = "none") +
  coord_cartesian(xlim = c(-0.55, 1.55), ylim = c(-0.05, 1.05), clip = "off") +
  labs(
    title = "network-bipartite · r · ggplot2 · anyplot.ai",
    caption = paste0("Node size encodes number of connections; edge opacity encodes ",
                     tolower(WEIGHT))
  ) +
  guides(color = guide_legend(override.aes = list(size = 5))) +
  theme_void(base_size = 8) +
  theme(
    plot.background  = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background = element_rect(fill = PAGE_BG, color = NA),
    plot.title       = element_text(color = INK, size = 15, face = "bold", hjust = 0.5, margin = margin(b = 8)),
    plot.caption     = element_text(color = INK_MUTED, size = 8, hjust = 0.5, margin = margin(t = 10)),
    legend.position  = "top",
    legend.text      = element_text(color = INK_SOFT, size = 8),
    legend.key       = element_rect(fill = PAGE_BG, color = NA),
    plot.margin      = margin(t = 20, r = 50, b = 20, l = 50)
  )

# --- Save --------------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)
