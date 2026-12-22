#' anyplot.ai
#' fishbone-basic: Fishbone Diagram for Root Cause Analysis (Ishikawa)
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 86/100 | Created: 2026-12-22

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint palette: one hue per category, in data order
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
PROBLEM   <- "Checkout timeouts during the peak sale"  # the effect at the head of the spine
LEAN      <- tan(25 * pi / 180)  # horizontal run per unit of height: bones lean 65° away from the head
SLOT      <- 0.30   # vertical room for one rib or one sub-cause row (in)
RIB_LEN   <- 0.32   # length of a cause rib (in)
TWIG_LEN  <- 0.22   # horizontal run of a sub-cause twig (in)
CAUSE_PT  <- 8      # cause label size (pt)
SUB_PT    <- 7      # sub-cause label size (pt)
CAT_PT    <- 10     # category label size (pt)
HEAD_PT   <- 10     # problem statement size (pt)
text_w <- function(s, pt) nchar(s) * 0.58 * pt / 72  # approximate text width in inches

# Columns: set these to your table's column names
CATEGORY  <- "Category"   # role: category
CAUSE     <- "Cause"      # role: cause
SUB_CAUSE <- "Sub-cause"  # role: sub_cause

# Data: replace this block with your own table, for example df <- read.csv("causes.csv", check.names = FALSE)
df <- tibble::tibble(
  !!CATEGORY := c(rep("Infrastructure", 3), rep("Application", 3), rep("Database", 3),
                  rep("Network", 2), rep("Process", 3), rep("Monitoring", 4)),
  !!CAUSE := c(
    "Autoscaling too slow", "Undersized cache nodes", "Noisy neighbour VM",
    "N+1 queries in cart", "Blocking payment call", "Memory leak in v4.2",
    "Missing orders index", "Row lock contention", "Pool size too small",
    "CDN cache misses", "Slow DNS resolver",
    "Load test skipped", "Deploy during sale", "No scaling runbook",
    "Alert threshold high", "No checkout tracing", "Dashboards lag 5 min", "Logs sampled at 1 %"
  ),
  !!SUB_CAUSE := c(
    "10 min cooldown", NA, NA,
    "ORM lazy loading", NA, NA,
    NA, "Noon batch job", NA,
    NA, NA,
    NA, "Freeze not enforced", NA,
    "Static thresholds", NA, NA, NA
  )
)

# Plot: reads only df and the constants above
cats <- unique(df[[CATEGORY]])
n_cat <- length(cats)

# One row per cause: its bone, side and distance from the spine (sub-causes take an extra row)
ribs <- df |>
  mutate(
    cat_i   = match(.data[[CATEGORY]], cats),
    pair    = ceiling(cat_i / 2),
    side    = if_else(cat_i %% 2 == 1, 1, -1),
    has_sub = !is.na(.data[[SUB_CAUSE]]) & nzchar(.data[[SUB_CAUSE]])
  ) |>
  group_by(cat_i) |>
  mutate(rows = cumsum(1 + has_sub) - has_sub) |>
  ungroup()

# Bones on one side share a length, so every category label sits beyond the outermost rib
side_rows <- ribs |> group_by(side, cat_i) |> summarise(n = max(rows + has_sub), .groups = "drop") |>
  group_by(side) |> summarise(n = max(n), .groups = "drop")
bone_h <- setNames((side_rows$n + 0.9) * SLOT, side_rows$side)

# Pair spacing: room for the widest rib, twig and label left of each bone
label_room <- max(RIB_LEN + 0.06 + text_w(ribs[[CAUSE]], CAUSE_PT),
                  RIB_LEN / 2 + TWIG_LEN + 0.06 + text_w(coalesce(ribs[[SUB_CAUSE]], ""), SUB_PT))
pair_gap <- label_room + 0.25
pair_x <- (seq_len(ceiling(n_cat / 2)) - 1) * pair_gap

ribs <- ribs |>
  mutate(
    joint_x = pair_x[pair],
    y       = side * (rows - 0.4) * SLOT,
    bone_x  = joint_x - abs(y) * LEAN,
    end_x   = bone_x - RIB_LEN,
    twig_x0 = bone_x - RIB_LEN / 2,
    twig_x1 = twig_x0 - TWIG_LEN,
    twig_y  = y + side * SLOT
  )
subs <- ribs |> filter(has_sub)

bones <- tibble::tibble(cat_i = seq_len(n_cat)) |>
  mutate(
    category = cats[cat_i],
    side     = if_else(cat_i %% 2 == 1, 1, -1),
    joint_x  = pair_x[ceiling(cat_i / 2)],
    tip_y    = side * bone_h[as.character(side)],
    tip_x    = joint_x - abs(tip_y) * LEAN
  )

# Spine runs from the tail (left of the widest labels) into the head box
head_lines <- strwrap(PROBLEM, width = 22)
head_w <- max(text_w(head_lines, HEAD_PT)) * 1.2 + 0.3  # bold text runs wider
head_x <- max(pair_x) + 0.45
tail_x <- min(c(ribs$end_x - text_w(ribs[[CAUSE]], CAUSE_PT),
                subs$twig_x1 - text_w(subs[[SUB_CAUSE]], SUB_PT),
                bones$tip_x - text_w(bones$category, CAT_PT) / 2)) - 0.08

# Pad the drawing to the panel's aspect ratio, so one data unit stays one inch
x_lim <- c(tail_x - 0.05, head_x + head_w + 0.05)
y_lim <- c(-bone_h[["-1"]] - 0.3, bone_h[["1"]] + 0.3)
panel_w <- 7.75
panel_h <- 3.95
x_pad <- max(0, panel_w * diff(y_lim) / panel_h - diff(x_lim)) / 2
y_pad <- max(0, panel_h * diff(x_lim) / panel_w - diff(y_lim)) / 2
x_lim <- x_lim + c(-x_pad, x_pad)
y_lim <- y_lim + c(-y_pad, y_pad)

colors <- setNames(IMPRINT_PALETTE[seq_len(n_cat)], cats)
ribs$category  <- ribs[[CATEGORY]]
subs$category  <- subs[[CATEGORY]]
pt_mm <- 1 / .pt

p <- ggplot() +
  # Spine and head
  annotate("segment", x = tail_x, xend = head_x, y = 0, yend = 0, color = INK, linewidth = 1.4) +
  annotate("rect", xmin = head_x, xmax = head_x + head_w,
           ymin = -0.12 - 0.09 * length(head_lines), ymax = 0.12 + 0.09 * length(head_lines),
           fill = ELEVATED_BG, color = INK, linewidth = 0.8) +
  annotate("text", x = head_x + head_w / 2, y = 0, label = paste(head_lines, collapse = "\n"),
           color = INK, fontface = "bold", size = HEAD_PT * pt_mm, lineheight = 0.95) +
  # Category bones and their names
  geom_segment(data = bones, aes(x = joint_x, y = 0, xend = tip_x, yend = tip_y, color = category),
               linewidth = 1.1, lineend = "round") +
  geom_text(data = bones, aes(x = tip_x, y = tip_y + side * 0.06, label = category,
                              vjust = if_else(side > 0, 0, 1)),
            color = INK, fontface = "bold", size = CAT_PT * pt_mm) +
  # Cause ribs
  geom_segment(data = ribs, aes(x = bone_x, y = y, xend = end_x, yend = y, color = category),
               linewidth = 0.7) +
  geom_text(data = ribs, aes(x = end_x - 0.05, y = y, label = .data[[CAUSE]]),
            hjust = 1, color = INK, size = CAUSE_PT * pt_mm) +
  # Sub-cause twigs
  geom_segment(data = subs, aes(x = twig_x0, y = y, xend = twig_x1, yend = twig_y, color = category),
               linewidth = 0.45) +
  geom_text(data = subs, aes(x = twig_x1 - 0.04, y = twig_y, label = .data[[SUB_CAUSE]]),
            hjust = 1, color = INK_SOFT, fontface = "italic", size = SUB_PT * pt_mm) +
  scale_color_manual(values = colors, guide = "none") +
  coord_fixed(xlim = x_lim, ylim = y_lim, expand = FALSE, clip = "off") +
  labs(title = "fishbone-basic · r · ggplot2 · anyplot.ai") +
  theme_void() +
  theme(
    plot.background = element_rect(fill = PAGE_BG, color = PAGE_BG),
    plot.title      = element_text(color = INK, size = 12, hjust = 0.5, margin = margin(b = 6)),
    plot.margin     = margin(10, 10, 10, 10)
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
