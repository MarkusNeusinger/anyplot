#' anyplot.ai
#' cat-box-strip: Box Plot with Strip Overlay
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-09-02

library(ggplot2)
library(ragg)

# --- Theme tokens -------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)  # INK at 15 %, the style guide's grid tone
BRAND       <- "#009E73"  # Imprint palette position 1 — always first series

# Columns: set these to your table's column names
FERTILIZER   <- "Fertilizer Treatment"  # role: category
PLANT_HEIGHT <- "Plant Height (cm)"     # role: value

# Data: replace this block with your own table, for example df <- read.csv("plants.csv", check.names = FALSE)
set.seed(42)
fertilizers <- c("Control", "Nitrogen", "Phosphorus", "Compost")
group_mean  <- c(Control = 18, Nitrogen = 27, Phosphorus = 22, Compost = 25)
group_sd    <- c(Control = 3.5, Nitrogen = 5.0, Phosphorus = 4.0, Compost = 4.5)
n_per_group <- 60
df <- tibble::tibble(
  !!FERTILIZER   := factor(rep(fertilizers, each = n_per_group), levels = fertilizers),
  !!PLANT_HEIGHT := rnorm(
    length(fertilizers) * n_per_group,
    mean = rep(group_mean[fertilizers], each = n_per_group),
    sd   = rep(group_sd[fertilizers], each = n_per_group)
  )
)

# Plot: reads only df and the constants above
title_text <- "cat-box-strip · r · ggplot2 · anyplot.ai"

p <- ggplot(df, aes(x = .data[[FERTILIZER]], y = .data[[PLANT_HEIGHT]])) +
  geom_boxplot(
    color = INK_SOFT,
    fill = ELEVATED_BG,
    outlier.shape = NA,
    linewidth = 0.65,
    width = 0.5
  ) +
  geom_jitter(
    width = 0.15,
    height = 0,
    size = 2.6,
    alpha = 0.45,
    color = BRAND,
    stroke = 0
  ) +
  stat_summary(
    fun = mean,
    geom = "point",
    shape = 18,
    size = 3.2,
    color = INK
  ) +
  labs(
    title = title_text,
    x = FERTILIZER,
    y = PLANT_HEIGHT
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.x = element_blank(),
    panel.grid.minor  = element_blank(),
    panel.grid.major.y = element_line(color = GRID, linewidth = 0.3),
    axis.title        = element_text(color = INK, size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    axis.ticks        = element_blank(),
    plot.title        = element_text(color = INK, size = 12, face = "plain"),
    legend.position   = "none"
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
