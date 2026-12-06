#' anyplot.ai
#' sunburst-basic: Basic Sunburst Chart
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(ragg)

set.seed(42)

# --- Theme tokens -------------------------------------------------------
THEME    <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG  <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK      <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# WCAG relative luminance, used to pick readable ink for wedge labels
relative_luminance <- function(hex) {
  channel <- grDevices::col2rgb(hex) / 255
  linear <- ifelse(channel <= 0.03928, channel / 12.92, ((channel + 0.055) / 1.055)^2.4)
  sum(c(0.2126, 0.7152, 0.0722) * linear)
}

# Ink with the higher WCAG contrast ratio against a fill
pick_ink <- function(fill_hex) {
  dark <- "#1A1A17"
  light <- "#FFFDF6"
  lum_fill <- relative_luminance(fill_hex)
  contrast_dark <- (lum_fill + 0.05) / (relative_luminance(dark) + 0.05)
  contrast_light <- (relative_luminance(light) + 0.05) / (lum_fill + 0.05)
  if (contrast_dark >= contrast_light) dark else light
}

# Alpha-composite `hex` over `bg_hex` so luminance (and therefore ink choice)
# reflects what actually renders on screen, not the undiluted wedge hue —
# the outer ring is drawn at alpha = 0.55, which shifts it toward PAGE_BG.
blend_hex <- function(hex, bg_hex, alpha) {
  fg <- as.vector(grDevices::col2rgb(hex))
  bg <- as.vector(grDevices::col2rgb(bg_hex))
  blended <- alpha * fg + (1 - alpha) * bg
  grDevices::rgb(blended[1], blended[2], blended[3], maxColorValue = 255)
}

# Angle (degrees) for a label sitting at mid-fraction `mid` of the circle,
# flipped so text never renders upside down
wedge_label_angle <- function(mid_frac) {
  raw <- ((90 - 360 * mid_frac + 180) %% 360) - 180
  case_when(
    raw < -90 ~ raw + 180,
    raw > 90  ~ raw - 180,
    TRUE      ~ raw
  )
}

# Columns: set these to your table's column names
DEPARTMENT <- "Department"                # role: level_1
TEAM       <- "Team"                      # role: level_2
BUDGET     <- "Annual budget (k USD)"     # role: value

# Data: replace this block with your own table, for example df <- read.csv("budget.csv", check.names = FALSE)
df <- tibble::tibble(
  !!DEPARTMENT := rep(c("Engineering", "Sales", "Marketing", "Operations"), times = c(3, 2, 3, 3)),
  !!TEAM       := c("Platform", "Infrastructure", "Data Science", "Enterprise", "SMB",
                    "Brand", "Growth", "Content", "Facilities", "HR", "Finance"),
  !!BUDGET     := c(1450, 980, 760, 1120, 640, 540, 480, 310, 420, 380, 350)
)

# Plot: reads only df and the constants above
leaves <- df %>%
  transmute(grp = .data[[DEPARTMENT]], leaf = .data[[TEAM]], amt = .data[[BUDGET]])

dept_order <- leaves %>%
  group_by(grp) %>%
  summarise(total = sum(amt), .groups = "drop") %>%
  arrange(desc(total)) %>%
  mutate(
    frac_end   = cumsum(total) / sum(total),
    frac_start = lag(frac_end, default = 0),
    fill_hex   = IMPRINT_PALETTE[seq_len(n())],
    label_ink  = sapply(fill_hex, pick_ink),
    grp        = factor(grp, levels = grp)
  )

leaves <- leaves %>%
  mutate(grp = factor(grp, levels = levels(dept_order$grp))) %>%
  arrange(grp, desc(amt)) %>%
  left_join(dept_order, by = "grp") %>%
  group_by(grp) %>%
  mutate(
    team_end   = frac_start + (cumsum(amt) / sum(amt)) * (frac_end - frac_start),
    team_start = lag(team_end, default = first(frac_start))
  ) %>%
  ungroup()

# Ring 1 (inner) — department totals. Label size scales down for narrow
# wedges so long department names never overflow their own slice.
dept_df <- dept_order %>%
  mutate(
    xmin  = 0.15, xmax = 0.95,
    mid   = (frac_start + frac_end) / 2,
    angle = wedge_label_angle(mid),
    span  = frac_end - frac_start,
    label_size = pmin(2.5, pmax(1.8, (span * 45) / sqrt(nchar(as.character(grp)))))
  )

# Ring 2 (outer) — teams within each department. Wedges render at
# alpha = 0.55 over PAGE_BG, so label_ink must be recomputed from that
# composited color rather than reused from the solid inner-ring hue —
# otherwise the ink stays white even where the light-theme blend washes
# the wedge toward pastel.
team_df <- leaves %>%
  mutate(
    xmin       = 1.05, xmax = 1.95,
    mid        = (team_start + team_end) / 2,
    angle      = wedge_label_angle(mid),
    span       = team_end - team_start,
    show_label = span > 0.035,
    blended    = mapply(blend_hex, fill_hex, MoreArgs = list(bg_hex = PAGE_BG, alpha = 0.55)),
    label_ink  = sapply(blended, pick_ink)
  )

plot_title <- "sunburst-basic · r · ggplot2 · anyplot.ai"
title_size <- round(12 * min(1, 67 / nchar(plot_title)))

p <- ggplot() +
  geom_rect(
    data = dept_df,
    aes(xmin = xmin, xmax = xmax, ymin = frac_start, ymax = frac_end, fill = grp),
    color = PAGE_BG, linewidth = 1.0
  ) +
  geom_rect(
    data = team_df,
    aes(xmin = xmin, xmax = xmax, ymin = team_start, ymax = team_end, fill = grp),
    color = PAGE_BG, linewidth = 1.0, alpha = 0.55
  ) +
  geom_text(
    data = dept_df,
    aes(x = (xmin + xmax) / 2, y = mid, label = grp, angle = angle,
        color = label_ink, size = label_size),
    fontface = "bold"
  ) +
  scale_size_identity() +
  geom_text(
    data = filter(team_df, show_label),
    aes(x = (xmin + xmax) / 2, y = mid, label = leaf, angle = angle, color = label_ink),
    size = 2.6
  ) +
  scale_fill_manual(
    values = setNames(dept_order$fill_hex, as.character(dept_order$grp)),
    name   = DEPARTMENT
  ) +
  scale_color_identity() +
  coord_polar(theta = "y") +
  scale_x_continuous(limits = c(0, 2), expand = c(0, 0)) +
  scale_y_continuous(limits = c(0, 1), expand = c(0, 0)) +
  labs(title = plot_title) +
  theme_void(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    plot.title        = element_text(color = INK, size = title_size, face = "bold",
                                      hjust = 0.5, margin = margin(b = 10)),
    legend.title      = element_text(color = INK, size = 10),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.background = element_rect(fill = PAGE_BG, color = NA),
    legend.key        = element_rect(fill = PAGE_BG, color = NA),
    plot.margin       = margin(10, 10, 10, 10)
  )

# --- Save -------------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)
