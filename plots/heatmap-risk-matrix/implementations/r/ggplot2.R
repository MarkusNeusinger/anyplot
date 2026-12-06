#' anyplot.ai
#' heatmap-risk-matrix: Risk Assessment Matrix (Probability vs Impact)
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"

# Semantic risk zone colors: Imprint green, amber anchor, Imprint ochre, Imprint red
ZONE_COLORS <- c(
  "Low (1–4)"        = "#009E73",
  "Medium (5–9)"     = "#DDCC77",
  "High (10–16)"     = "#BD8233",
  "Critical (20–25)" = "#AE3030"
)

# Text on the zone fills: dark ink on green, amber and ochre, light on red (fills are opaque, so identical in both themes)
ZONE_TEXT <- c(
  "Low (1–4)"        = "#1A1A17",
  "Medium (5–9)"     = "#1A1A17",
  "High (10–16)"     = "#1A1A17",
  "Critical (20–25)" = "#FAF8F1"
)

# Axis tick text for ratings 1..5
LIKELIHOOD_TICKS <- c("Rare", "Unlikely", "Possible", "Likely", "Almost\nCertain")
IMPACT_TICKS     <- c("Negligible", "Minor", "Moderate", "Major", "Catastrophic")

# Columns: set these to your table's column names
RISK       <- "Risk"        # role: risk_name
LIKELIHOOD <- "Likelihood"  # role: likelihood
IMPACT     <- "Impact"      # role: impact

# Data: replace this block with your own table, for example df <- read.csv("risks.csv", check.names = FALSE)
set.seed(42)
df <- tibble::tibble(
  !!RISK       := c("Budget Overrun", "Staff Turnover", "Scope Creep", "Data Breach",
                    "Ransomware", "Tech Debt", "Regulatory Change", "Integration Issues",
                    "User Adoption", "Vendor Delay", "Network Outage", "Critical Dependency"),
  !!LIKELIHOOD := c(4, 3, 5, 2, 3, 3, 2, 3, 4, 4, 2, 4),
  !!IMPACT     := c(4, 4, 3, 5, 5, 3, 3, 2, 2, 3, 4, 5)
)

# Plot: reads only df and the constants above
n_levels <- max(length(LIKELIHOOD_TICKS), length(IMPACT_TICKS))

# Background matrix: every likelihood x impact cell, scored and zoned
grid_df <- expand.grid(x = seq_along(LIKELIHOOD_TICKS), y = seq_along(IMPACT_TICKS)) |>
  mutate(
    score = x * y,
    zone  = case_when(
      score >= 20 ~ "Critical (20–25)",
      score >= 10 ~ "High (10–16)",
      score >= 5  ~ "Medium (5–9)",
      TRUE        ~ "Low (1–4)"
    ),
    zone = factor(zone, levels = names(ZONE_COLORS)),
    txt  = unname(ZONE_TEXT[as.character(zone)])
  )

# Small jitter keeps each marker inside its own cell
df <- df |>
  mutate(
    jx    = .data[[LIKELIHOOD]] + runif(n(), -0.1, 0.1),
    jy    = .data[[IMPACT]] - 0.14 + runif(n(), -0.05, 0.05),
    label = gsub(" ", "\n", .data[[RISK]]),
    txt   = unname(ZONE_TEXT[as.character(
      grid_df$zone[match(paste(.data[[LIKELIHOOD]], .data[[IMPACT]]), paste(grid_df$x, grid_df$y))]
    )])
  )

p <- ggplot() +
  geom_tile(
    data = grid_df,
    aes(x = x, y = y, fill = zone),
    color = PAGE_BG, linewidth = 1.2
  ) +
  # Outline the Critical cells (score >= 20) in ink
  geom_tile(
    data = filter(grid_df, zone == "Critical (20–25)"),
    aes(x = x, y = y),
    fill = NA, color = INK, linewidth = 0.9
  ) +
  # Cell score in the bottom-left corner
  geom_text(
    data = grid_df,
    aes(x = x - 0.4, y = y - 0.4, label = score, color = txt),
    size = 2.6, hjust = 0, vjust = 0, fontface = "bold"
  ) +
  geom_point(
    data = df,
    aes(x = jx, y = jy),
    shape = 21, size = 4.5, fill = PAGE_BG, color = INK, stroke = 1.8
  ) +
  geom_text(
    data = df,
    aes(x = jx, y = jy + 0.19, label = label, color = txt),
    size = 2.3, vjust = 0, hjust = 0.5, lineheight = 0.85
  ) +
  scale_color_identity() +
  scale_x_continuous(
    breaks = seq_along(LIKELIHOOD_TICKS), labels = LIKELIHOOD_TICKS,
    limits = c(0.5, n_levels + 0.5), expand = c(0, 0)
  ) +
  scale_y_continuous(
    breaks = seq_along(IMPACT_TICKS), labels = IMPACT_TICKS,
    limits = c(0.5, n_levels + 0.5), expand = c(0, 0)
  ) +
  scale_fill_manual(values = ZONE_COLORS, guide = guide_legend(nrow = 1, title.position = "top")) +
  labs(
    x = LIKELIHOOD, y = IMPACT, fill = "Risk Level",
    title = "heatmap-risk-matrix · r · ggplot2 · anyplot.ai"
  ) +
  coord_fixed() +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major  = element_blank(),
    panel.grid.minor  = element_blank(),
    panel.border      = element_blank(),
    axis.title        = element_text(color = INK, size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    axis.text.x       = element_text(angle = 20, hjust = 1, vjust = 1),
    plot.title        = element_text(color = INK, size = 12, face = "bold",
                                     margin = margin(b = 14)),
    legend.background = element_rect(fill = ELEVATED_BG, color = INK_SOFT, linewidth = 0.3),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.title      = element_text(color = INK, size = 10),
    legend.position   = "bottom",
    legend.margin     = margin(6, 8, 6, 8),
    legend.key.size   = unit(1.0, "lines"),
    legend.key        = element_rect(color = INK_SOFT, linewidth = 0.3),
    plot.margin       = margin(18, 18, 18, 18)
  )

# Save: square canvas, 6 x 6 in at 400 dpi = 2400 x 2400 px
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)
