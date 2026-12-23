#' anyplot.ai
#' line-lorenz: Lorenz Curve with Gini Coefficient
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Created: 2026-12-23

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
GRID        <- alpha(INK, 0.15)

# Imprint palette: all eight positions, one per group in data order
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
EQUALITY_LABEL_AT <- 0.30  # position of the "Line of equality" label along the 0-1 diagonal

# Columns: set these to your table's column names
UNIVERSITY   <- "University"                             # role: group
FACULTY      <- "Cumulative share of faculty"            # role: population_share
FUNDING      <- "Cumulative share of research funding"   # role: income_share

# Data: replace this block with your own table, for example df <- read.csv("lorenz.csv", check.names = FALSE)
set.seed(42)
universities <- c("Aldmere Polytechnic", "Brackwater University", "Corrin Institute of Science")
faculty_sizes <- c(60, 85, 45)
funding_spread <- c(0.55, 0.95, 1.35)  # sdlog of annual grant income per researcher
df <- bind_rows(lapply(seq_along(universities), function(i) {
  grants <- sort(rlnorm(faculty_sizes[i], meanlog = 12, sdlog = funding_spread[i]))
  tibble::tibble(
    !!UNIVERSITY := universities[i],
    !!FACULTY    := c(0, seq_along(grants) / length(grants)),
    !!FUNDING    := c(0, cumsum(grants) / sum(grants))
  )
}))

# Plot: reads only df and the constants above
df <- df |>
  mutate(!!UNIVERSITY := factor(.data[[UNIVERSITY]], levels = unique(.data[[UNIVERSITY]]))) |>
  arrange(.data[[UNIVERSITY]], .data[[FACULTY]])

# Gini = 1 - 2 * area under the curve (trapezoidal rule), per group
gini <- df |>
  filter(!is.na(.data[[FACULTY]]), !is.na(.data[[FUNDING]])) |>
  group_by(.data[[UNIVERSITY]]) |>
  summarise(
    gini = {
      x <- .data[[FACULTY]]
      y <- .data[[FUNDING]]
      1 - sum(diff(x) * (head(y, -1) + tail(y, -1)))
    },
    .groups = "drop"
  )
group_labels <- setNames(
  sprintf("%s  (Gini %.2f)", gini[[UNIVERSITY]], gini$gini),
  as.character(gini[[UNIVERSITY]])
)

# Shade the widest gap first, so each nested gap ends up tinted by its own curve
draw_order <- as.character(gini[[UNIVERSITY]][order(-gini$gini)])
df <- df |> mutate(shade_order = factor(as.character(.data[[UNIVERSITY]]), levels = draw_order))

# Opaque faint tints (16 % of the curve color over the page), so stacked gaps never mix:
# each ribbon covers the wider ones beneath it and the area above a curve keeps its own hue
TINT_SHARE <- 0.16
TINTS <- col_mix(IMPRINT_PALETTE, PAGE_BG, amount = 1 - TINT_SHARE)

title_text <- "line-lorenz · r · ggplot2 · anyplot.ai"

p <- ggplot(df, aes(x = .data[[FACULTY]], color = .data[[UNIVERSITY]], fill = .data[[UNIVERSITY]])) +
  geom_ribbon(aes(ymin = .data[[FUNDING]], ymax = .data[[FACULTY]], group = shade_order),
              color = NA) +
  annotate("segment", x = 0, y = 0, xend = 1, yend = 1,
           color = INK_SOFT, linewidth = 0.7, linetype = "dashed") +
  annotate("text", x = EQUALITY_LABEL_AT, y = EQUALITY_LABEL_AT + 0.03, label = "Line of equality", angle = 45,
           color = INK_SOFT, size = 3.2, hjust = 0.5, vjust = 0) +
  geom_line(aes(y = .data[[FUNDING]]), linewidth = 1.3) +
  scale_color_manual(values = IMPRINT_PALETTE, labels = group_labels) +
  scale_fill_manual(values = TINTS, labels = group_labels) +
  scale_x_continuous(labels = percent_format(accuracy = 1), breaks = seq(0, 1, 0.2),
                     expand = expansion(mult = 0.01)) +
  scale_y_continuous(labels = percent_format(accuracy = 1), breaks = seq(0, 1, 0.2),
                     expand = expansion(mult = 0.01)) +
  coord_equal(xlim = c(0, 1), ylim = c(0, 1)) +
  labs(
    title = title_text,
    x = paste0(FACULTY, ", sorted from lowest funding (%)"),
    y = paste(FUNDING, "(%)", sep = " "),
    color = UNIVERSITY, fill = UNIVERSITY
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major  = element_line(color = GRID, linewidth = 0.3),
    panel.grid.minor  = element_blank(),
    axis.line         = element_line(color = INK_SOFT, linewidth = 0.4),
    axis.title        = element_text(color = INK, size = 10),
    axis.title.x      = element_text(margin = margin(t = 8)),
    axis.title.y      = element_text(margin = margin(r = 8)),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    plot.title        = element_text(color = INK, size = 12, face = "bold", hjust = 0.5,
                                     margin = margin(b = 10)),
    legend.position          = "inside",
    legend.position.inside   = c(0.03, 0.97),
    legend.justification     = c(0, 1),
    legend.background = element_rect(fill = ELEVATED_BG, color = NA),
    legend.margin     = margin(6, 8, 6, 8),
    legend.key.width  = unit(1.4, "lines"),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.title      = element_text(color = INK, size = 9),
    plot.margin       = margin(14, 18, 12, 12)
  )

# Save
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)
