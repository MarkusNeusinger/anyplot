#' anyplot.ai
#' scatter-text: Scatter Plot with Text Labels Instead of Points
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-11-22

library(ggplot2)
library(ragg)

# --- Theme tokens (Imprint palette) -----------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)
IMPRINT     <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                 "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
PRICE   <- "Price (USD)"      # role: x
QUALITY <- "Quality rating"   # role: y
PRODUCT <- "Product"          # role: label

# Data: replace this block with your own table, for example df <- read.csv("headphones.csv", check.names = FALSE)
# Scenario: fictional wireless headphones positioned by price vs. review-based quality rating
set.seed(42)
df <- tibble::tibble(
  !!PRODUCT := c("BassBud", "QuietOne", "StudioPro", "PocketPod", "AeroTune",
                 "DeepWave", "SonicLoop", "EchoFit", "ClearBeat", "Maestro X",
                 "VoltBeat", "NanoBuds", "ZenCans", "PulseAir", "Orbit ANC",
                 "TrueTone", "SoundNest", "RunBeat", "HaloSound", "Aria One"),
  !!PRICE   := c(179, 59, 749, 29, 249,
                 399, 129, 89, 299, 899,
                 99, 39, 549, 149, 349,
                 199, 119, 69, 449, 649),
  !!QUALITY := c(84, 68, 96, 58, 87,
                 91, 76, 72, 88, 97,
                 74, 62, 94, 80, 90,
                 82, 77, 70, 92, 95)
)

# Plot
p <- ggplot(df, aes(x = .data[[PRICE]], y = .data[[QUALITY]], label = .data[[PRODUCT]])) +
  geom_text(
    color = IMPRINT[1],
    size = 3.2,
    alpha = 0.9,
    fontface = "plain"
  ) +
  labs(
    title = "scatter-text · r · ggplot2 · anyplot.ai",
    x = PRICE,
    y = QUALITY
  ) +
  scale_x_continuous(labels = scales::label_dollar(), expand = expansion(mult = 0.08)) +
  scale_y_continuous(expand = expansion(mult = 0.06)) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major  = element_line(color = GRID, linewidth = 0.3),
    panel.grid.minor  = element_blank(),
    axis.title        = element_text(color = INK, size = 10, face = "plain"),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    axis.ticks        = element_line(color = INK_SOFT, linewidth = 0.3),
    axis.ticks.length = unit(0.15, "cm"),
    plot.title        = element_text(color = INK, size = 12, face = "plain", margin = margin(b = 10))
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
