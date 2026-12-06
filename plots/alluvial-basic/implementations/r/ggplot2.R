#' anyplot.ai
#' alluvial-basic: Basic Alluvial Diagram
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens
THEME     <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG   <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK       <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT  <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED <- if (THEME == "light") "#6B6A63" else "#A8A79F"

# Imprint palette: all eight positions, one per category in order
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
SEMANTIC    <- c(Undeclared = INK_MUTED)  # undecided majors read as "other"
NODE_WIDTH  <- 0.055                      # half-width of a block, in stage units
GAP_SHARE   <- 0.015                      # gap between stacked blocks, share of the largest column

# Columns: set these to your table's column names
TIME_POINT    <- "Academic year"       # role: time_point
CATEGORY      <- "Major"               # role: category
NEXT_CATEGORY <- "Major next year"     # role: extra
VALUE         <- "Students in major"   # role: value
FLOW          <- "Students switching"  # role: flow

# Data: replace this block with your own table, for example df <- read.csv("transitions.csv", check.names = FALSE)
# One row per band between neighbouring years; the last year has one row per block and no band.
set.seed(42)
majors <- c("STEM", "Business", "Arts", "Undeclared")
years  <- c("Year 1", "Year 2", "Year 3")
# rows = major this year, columns = major next year
moves <- list(
  matrix(c(350, 30, 20, 20,  40, 300, 10, 30,  10, 20, 100, 20,  60, 30, 10, 150), nrow = 4, byrow = TRUE),
  matrix(c(380, 40, 20, 20,  20, 320, 20, 20,  15, 20, 90, 15,  40, 25, 15, 140), nrow = 4, byrow = TRUE)
)
bands <- bind_rows(lapply(seq_along(moves), function(s) {
  tibble::tibble(
    !!TIME_POINT    := years[s],
    !!CATEGORY      := rep(majors, each = 4),
    !!NEXT_CATEGORY := rep(majors, times = 4),
    !!FLOW          := as.vector(t(moves[[s]]))
  )
})) |>
  group_by(.data[[TIME_POINT]], .data[[CATEGORY]]) |>
  mutate(!!VALUE := sum(.data[[FLOW]])) |>
  ungroup()
last_year <- tibble::tibble(
  !!TIME_POINT    := years[length(years)],
  !!CATEGORY      := majors,
  !!NEXT_CATEGORY := NA_character_,
  !!FLOW          := NA_real_,
  !!VALUE         := colSums(moves[[length(moves)]])
)
df <- bind_rows(bands, last_year)

# Plot: reads only df and the constants above
time_levels <- unique(df[[TIME_POINT]])
cat_levels  <- unique(df[[CATEGORY]])

CATEGORY_COLORS <- setNames(IMPRINT_PALETTE[seq_along(cat_levels)], cat_levels)
CATEGORY_COLORS[names(SEMANTIC)[names(SEMANTIC) %in% cat_levels]] <- SEMANTIC[names(SEMANTIC) %in% cat_levels]

df <- df |>
  mutate(
    stage    = match(.data[[TIME_POINT]], time_levels),
    category = factor(.data[[CATEGORY]], levels = cat_levels),
    target   = factor(.data[[NEXT_CATEGORY]], levels = cat_levels)
  )

# Blocks: one per stage and category, stacked in the data's category order
blocks <- df |>
  distinct(stage, category, size = .data[[VALUE]]) |>
  arrange(stage, category)
gap <- GAP_SHARE * max(tapply(blocks$size, blocks$stage, sum))
blocks <- blocks |>
  group_by(stage) |>
  mutate(ymax = cumsum(size) + gap * (row_number() - 1), ymin = ymax - size) |>
  ungroup()

# Bands: each flow leaves its block and enters the target block, stacked inside both
flows <- df |>
  filter(!is.na(target)) |>
  transmute(row_id = row_number(), stage_from = stage, stage_to = stage + 1,
            category, target, size = .data[[FLOW]])

out_pos <- flows |>
  group_by(stage_from, category) |>
  arrange(target, .by_group = TRUE) |>
  mutate(hi = cumsum(size), lo = hi - size) |>
  ungroup() |>
  left_join(transmute(blocks, stage_from = stage, category, base = ymin), by = c("stage_from", "category")) |>
  transmute(row_id, y0_from = base + lo, y1_from = base + hi)

in_pos <- flows |>
  group_by(stage_to, target) |>
  arrange(category, .by_group = TRUE) |>
  mutate(hi = cumsum(size), lo = hi - size) |>
  ungroup() |>
  left_join(transmute(blocks, stage_to = stage, target = category, base = ymin), by = c("stage_to", "target")) |>
  transmute(row_id, y0_to = base + lo, y1_to = base + hi)

flows <- flows |>
  left_join(out_pos, by = "row_id") |>
  left_join(in_pos, by = "row_id")

# Smoothstep S-curve between the two ends of a band
smooth_band <- function(f, n = 40) {
  t <- seq(0, 1, length.out = n)
  w <- t^2 * (3 - 2 * t)
  tibble::tibble(
    row_id   = f$row_id,
    category = f$category,
    x        = f$stage_from + t,
    ymin     = f$y0_from + w * (f$y0_to - f$y0_from),
    ymax     = f$y1_from + w * (f$y1_to - f$y1_from)
  )
}
ribbons <- bind_rows(lapply(seq_len(nrow(flows)), function(i) smooth_band(flows[i, ])))

# Category names beside the first and the last column
first_stage <- min(blocks$stage)
last_stage  <- max(blocks$stage)
block_labels <- blocks |>
  filter(stage %in% c(first_stage, last_stage)) |>
  mutate(
    y     = (ymin + ymax) / 2,
    x     = if_else(stage == first_stage, stage - NODE_WIDTH - 0.03, stage + NODE_WIDTH + 0.03),
    hjust = if_else(stage == first_stage, 1, 0)
  )
# Inner columns have flows on both sides, so their names sit on the block itself
inner_labels <- blocks |>
  filter(!stage %in% c(first_stage, last_stage)) |>
  mutate(y = (ymin + ymax) / 2, x = as.numeric(stage))

p <- ggplot() +
  geom_ribbon(
    data = ribbons,
    aes(x = x, ymin = ymin, ymax = ymax, group = row_id, fill = category),
    color = INK, linewidth = 0.15, alpha = 0.45
  ) +
  geom_rect(
    data = blocks,
    aes(xmin = stage - NODE_WIDTH, xmax = stage + NODE_WIDTH,
        ymin = ymin, ymax = ymax, fill = category),
    color = PAGE_BG, linewidth = 0.6
  ) +
  geom_text(
    data = block_labels,
    aes(x = x, y = y, label = category, hjust = hjust),
    size = 4, color = INK
  ) +
  geom_label(
    data = inner_labels,
    aes(x = x, y = y, label = category),
    size = 3.6, color = INK, fill = PAGE_BG, linewidth = 0,
    label.padding = unit(0.18, "lines")
  ) +
  scale_fill_manual(values = CATEGORY_COLORS, guide = "none") +
  scale_x_continuous(
    breaks = seq_along(time_levels), labels = time_levels,
    expand = expansion(mult = c(0.18, 0.18))
  ) +
  scale_y_continuous(expand = expansion(mult = c(0.02, 0.04))) +
  labs(title = "alluvial-basic · r · ggplot2 · anyplot.ai", x = NULL, y = NULL) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background  = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background = element_rect(fill = PAGE_BG, color = NA),
    panel.grid       = element_blank(),
    axis.title       = element_blank(),
    axis.text.y      = element_blank(),
    axis.ticks       = element_blank(),
    axis.text.x      = element_text(color = INK_SOFT, size = 10),
    plot.title       = element_text(color = INK, size = 12),
    plot.margin      = margin(12, 20, 10, 20)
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
