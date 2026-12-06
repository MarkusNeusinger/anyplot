#' anyplot.ai
#' violin-split: Split Violin Plot
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-09-09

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

# Imprint palette
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
SUBJECT <- "Subject"     # role: category
SCORE   <- "Exam Score"  # role: value
COHORT  <- "Cohort"      # role: split_group

# Data: replace this block with your own table, for example df <- read.csv("scores.csv", check.names = FALSE)
set.seed(42)
score_params <- list(
  Math    = list(Control = c(mean = 68, sd = 9),  Tutoring = c(mean = 74, sd = 8)),
  Science = list(Control = c(mean = 71, sd = 8),  Tutoring = c(mean = 75, sd = 7)),
  English = list(Control = c(mean = 64, sd = 11), Tutoring = c(mean = 70, sd = 9)),
  History = list(Control = c(mean = 78, sd = 7),  Tutoring = c(mean = 79, sd = 7))
)
grid_rows <- expand.grid(group = c("Control", "Tutoring"), subject = names(score_params),
                         stringsAsFactors = FALSE)[, c("subject", "group")]
df <- tibble::tibble(
  !!SUBJECT := rep(grid_rows$subject, each = 180),
  !!COHORT  := rep(grid_rows$group, each = 180),
  !!SCORE   := unlist(mapply(
    function(s, g) pmin(pmax(rnorm(180, score_params[[s]][[g]]["mean"], score_params[[s]][[g]]["sd"]), 0), 100),
    grid_rows$subject, grid_rows$group, SIMPLIFY = FALSE, USE.NAMES = FALSE
  ))
)

# Plot: reads only df and the constants above
df <- df |> mutate(across(all_of(c(SUBJECT, COHORT)), \(v) factor(v, levels = unique(v))))
subjects   <- levels(df[[SUBJECT]])
cohorts    <- levels(df[[COHORT]])
half_width <- 0.42

# ggplot2 has no native split-violin geom: each half is a closed polygon whose
# outer edge follows a kernel density (cut at the data range) and whose inner
# edge runs straight down the category center, so both halves meet on it.
violin_polygons <- df |>
  group_by(across(all_of(c(SUBJECT, COHORT)))) |>
  reframe({
    values <- .data[[SCORE]][!is.na(.data[[SCORE]])]
    dens   <- density(values, n = 256, from = min(values), to = max(values))
    center <- as.integer(.data[[SUBJECT]][1])
    side   <- if (as.integer(.data[[COHORT]][1]) == 1) -1 else 1
    data.frame(
      x = c(center + side * dens$y / max(dens$y) * half_width, rep(center, length(dens$x))),
      y = c(dens$x, rev(dens$x))
    )
  }) |>
  mutate(poly_id = paste(.data[[SUBJECT]], .data[[COHORT]]))

# Median (long) and quartile (short) markers per half, inside each half-violin
markers <- df |>
  group_by(across(all_of(c(SUBJECT, COHORT)))) |>
  reframe(
    stat  = c("Q1", "Median", "Q3"),
    value = quantile(.data[[SCORE]], c(0.25, 0.5, 0.75), names = FALSE, na.rm = TRUE)
  ) |>
  mutate(
    center = as.integer(.data[[SUBJECT]]),
    side   = ifelse(as.integer(.data[[COHORT]]) == 1, -1, 1),
    reach  = half_width * ifelse(stat == "Median", 0.85, 0.4)
  )

# Callout on the subject with the largest cohort gap in medians
medians <- filter(markers, stat == "Median")
gaps <- tapply(ifelse(medians$side > 0, 1, -1) * medians$value, medians[[SUBJECT]], sum)
focus_subject <- names(which.max(abs(gaps)))
focus_gap     <- gaps[[focus_subject]]
focus_center  <- match(focus_subject, subjects)
focus_top     <- max(violin_polygons$y[violin_polygons[[SUBJECT]] == focus_subject]) + 3
callout_bracket <- data.frame(x = focus_center - half_width * 0.85,
                              xend = focus_center + half_width * 0.85, y = focus_top)
callout_label <- data.frame(x = focus_center, y = focus_top + 3.5,
                            label = sprintf("Largest gain: %s %+.1f pts", focus_subject, focus_gap))

p <- ggplot() +
  geom_polygon(data = violin_polygons,
               aes(x = x, y = y, group = poly_id, fill = .data[[COHORT]]),
               color = INK, linewidth = 0.25, alpha = 0.88) +
  geom_segment(data = markers,
               aes(x = center, xend = center + side * reach, y = value, yend = value,
                   linewidth = stat),
               color = INK) +
  geom_segment(data = callout_bracket,
               aes(x = x, xend = xend, y = y, yend = y),
               color = INK_SOFT, linewidth = 0.4) +
  geom_text(data = callout_label,
            aes(x = x, y = y, label = label),
            color = INK, size = 3.1, fontface = "bold") +
  scale_fill_manual(values = IMPRINT_PALETTE) +
  scale_linewidth_manual(values = c(Q1 = 0.35, Median = 0.8, Q3 = 0.35), guide = "none") +
  scale_x_continuous(breaks = seq_along(subjects), labels = subjects) +
  scale_y_continuous(expand = expansion(mult = c(0.03, 0.06))) +
  labs(
    title = "violin-split · r · ggplot2 · anyplot.ai",
    x = SUBJECT,
    y = SCORE,
    fill = COHORT
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.x = element_blank(),
    panel.grid.minor   = element_blank(),
    panel.grid.major.y = element_line(color = GRID, linewidth = 0.3),
    axis.title         = element_text(color = INK, size = 10),
    axis.text          = element_text(color = INK_SOFT, size = 8),
    axis.ticks         = element_blank(),
    plot.title         = element_text(color = INK, size = 12, face = "bold"),
    legend.position    = "top",
    legend.background  = element_rect(fill = ELEVATED_BG, color = NA),
    legend.text        = element_text(color = INK_SOFT, size = 8),
    legend.title       = element_text(color = INK, size = 10)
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
