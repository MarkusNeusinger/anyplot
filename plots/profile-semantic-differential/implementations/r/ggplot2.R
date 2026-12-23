#' anyplot.ai
#' profile-semantic-differential: Semantic Differential Profile (Polarity Profile)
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
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
SCALE_MIN <- 1  # the rating scale of a semantic differential runs from 1 to 7
SCALE_MAX <- 7
NEUTRAL   <- (SCALE_MIN + SCALE_MAX) / 2
GROUP_SHAPES <- c(21, 24, 22, 23, 25, 21, 24, 22)  # filled shapes, one per group, with an outline

# Columns: set these to your table's column names
ITEM_ORDER  <- "Item order"            # role: item_order
LEFT_POLE   <- "Left pole"             # role: left_pole
RIGHT_POLE  <- "Right pole"            # role: right_pole
HOBBY       <- "Hobby"                 # role: group
MEAN_RATING <- "Mean rating (1 to 7)"  # role: mean_rating

# Data: replace this block with your own table, for example df <- read.csv("ratings.csv", check.names = FALSE)
poles_left  <- c("relaxing", "solitary", "cheap", "easy to start", "tidy",
                 "quiet", "traditional", "useful", "indoor", "slow results")
poles_right <- c("stressful", "social", "costly", "hard to start", "messy",
                 "noisy", "modern", "decorative", "outdoor", "quick results")
ratings <- list(
  "Home baking"      = c(2.4, 4.6, 2.8, 2.2, 5.3, 2.9, 2.6, 2.3, 1.4, 5.8),
  "Woodworking"      = c(3.1, 2.3, 5.6, 5.4, 6.1, 6.3, 2.2, 2.9, 3.6, 2.4),
  "Indoor gardening" = c(1.7, 2.1, 3.2, 2.9, 4.4, 1.5, 4.3, 5.4, 2.8, 1.9)
)
df <- tibble::tibble(
  !!ITEM_ORDER  := rep(seq_along(poles_left), times = length(ratings)),
  !!LEFT_POLE   := rep(poles_left, times = length(ratings)),
  !!RIGHT_POLE  := rep(poles_right, times = length(ratings)),
  !!HOBBY       := rep(names(ratings), each = length(poles_left)),
  !!MEAN_RATING := unlist(ratings, use.names = FALSE)
)

# Plot: reads only df and the constants above
df <- df |>
  mutate(!!HOBBY := factor(.data[[HOBBY]], levels = unique(.data[[HOBBY]]))) |>
  arrange(.data[[HOBBY]], .data[[ITEM_ORDER]])

items <- df |>
  distinct(.data[[ITEM_ORDER]], .keep_all = TRUE) |>
  arrange(.data[[ITEM_ORDER]])
x_range   <- range(c(SCALE_MIN, SCALE_MAX, df[[MEAN_RATING]]), na.rm = TRUE)
top_row   <- min(items[[ITEM_ORDER]], na.rm = TRUE)
bottom_row <- max(items[[ITEM_ORDER]], na.rm = TRUE)
n_groups  <- nlevels(df[[HOBBY]])

p <- ggplot(df, aes(x = .data[[MEAN_RATING]], y = .data[[ITEM_ORDER]],
                    color = .data[[HOBBY]], fill = .data[[HOBBY]], shape = .data[[HOBBY]])) +
  annotate("segment", x = NEUTRAL, xend = NEUTRAL, y = top_row - 0.5, yend = bottom_row + 0.5,
           color = INK_SOFT, linewidth = 0.4, linetype = "dashed") +
  annotate("text", x = NEUTRAL, y = top_row - 0.75, label = "neutral",
           color = INK_SOFT, size = 2.6, fontface = "italic") +
  geom_path(linewidth = 0.9, alpha = 0.9, na.rm = TRUE) +
  geom_point(size = 3.2, stroke = 0.7, color = PAGE_BG, na.rm = TRUE) +
  scale_color_manual(values = IMPRINT_PALETTE) +
  scale_fill_manual(values = IMPRINT_PALETTE) +
  scale_shape_manual(values = GROUP_SHAPES) +
  scale_x_continuous(limits = x_range, breaks = seq(ceiling(x_range[1]), floor(x_range[2])),
                     expand = expansion(add = 0.25)) +
  scale_y_reverse(breaks = items[[ITEM_ORDER]], labels = items[[LEFT_POLE]],
                  expand = expansion(add = c(0.5, 0.95)),
                  sec.axis = dup_axis(labels = items[[RIGHT_POLE]], name = NULL)) +
  guides(color = guide_legend(override.aes = list(size = 3.6, linewidth = 0.9))) +
  labs(
    title = "profile-semantic-differential · r · ggplot2 · anyplot.ai",
    subtitle = sprintf("How %d home hobbies are perceived: mean rating per word pair", n_groups),
    x = MEAN_RATING, y = NULL, color = HOBBY, fill = HOBBY, shape = HOBBY
  ) +
  coord_cartesian(clip = "off") +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.x = element_line(color = GRID, linewidth = 0.3),
    panel.grid.major.y = element_line(color = alpha(INK, 0.08), linewidth = 0.3),
    panel.grid.minor   = element_blank(),
    axis.title.x       = element_text(color = INK, size = 10, margin = margin(t = 6)),
    axis.text.x        = element_text(color = INK_SOFT, size = 8),
    axis.text.y.left   = element_text(color = INK, size = 9, hjust = 1, margin = margin(r = 6)),
    axis.text.y.right  = element_text(color = INK, size = 9, hjust = 0, margin = margin(l = 6)),
    axis.line.x        = element_line(color = INK_SOFT, linewidth = 0.4),
    axis.ticks.x       = element_line(color = INK_SOFT, linewidth = 0.4),
    axis.ticks.length.x = unit(3, "pt"),
    plot.title         = element_text(color = INK, size = 12, face = "bold"),
    plot.subtitle      = element_text(color = INK_SOFT, size = 9, margin = margin(b = 6)),
    legend.position    = "top",
    legend.justification = "left",
    legend.background  = element_rect(fill = ELEVATED_BG, color = NA),
    legend.title       = element_text(color = INK, size = 9),
    legend.text        = element_text(color = INK_SOFT, size = 9),
    legend.key.width   = unit(22, "pt"),
    plot.margin        = margin(12, 16, 10, 12)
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
