#' anyplot.ai
#' scatter-regression-linear: Scatter Plot with Linear Regression
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(ragg)

# --- Theme tokens -------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID_COLOR  <- grDevices::adjustcolor(INK, alpha.f = 0.15)
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
AD_SPEND      <- "Advertising Spend ($ thousands)"  # role: x
SALES_REVENUE <- "Sales Revenue ($ thousands)"      # role: y

# Data: replace this block with your own table, for example df <- read.csv("sales.csv", check.names = FALSE)
set.seed(42)
n <- 150
ad_spend <- runif(n, 5, 50)
df <- tibble::tibble(
  !!AD_SPEND      := ad_spend,
  !!SALES_REVENUE := 2.4 * ad_spend + 18 + rnorm(n, 0, 12)
)

# Plot: reads only df and the constants above
fit <- lm(reformulate(sprintf("`%s`", AD_SPEND), sprintf("`%s`", SALES_REVENUE)), data = df)
slope <- unname(coef(fit)[2])
intercept <- unname(coef(fit)[1])
r_squared <- summary(fit)$r.squared

equation_label <- sprintf("y = %.2fx + %.2f\nR² = %.3f", slope, intercept, r_squared)

# --- Title (fontsize scales with length, see plot-generator.md) -----------
title_text <- paste0(
  "Linear Regression of Sales on Ad Spend · scatter-regression-linear · ",
  "r · ggplot2 · anyplot.ai"
)
title_len <- nchar(title_text)
title_size <- if (title_len > 67) round(12 * 67 / title_len) else 12
title_size <- max(title_size, 8)

# --- Plot -------------------------------------------------------------------
p <- ggplot(df, aes(x = .data[[AD_SPEND]], y = .data[[SALES_REVENUE]])) +
  geom_smooth(
    method = "lm", formula = y ~ x, se = TRUE, level = 0.95,
    color = IMPRINT_PALETTE[3], fill = IMPRINT_PALETTE[3],
    linewidth = 1.4, alpha = 0.22
  ) +
  geom_point(
    shape = 21, fill = IMPRINT_PALETTE[1], color = PAGE_BG,
    size = 3, stroke = 0.3, alpha = 0.7
  ) +
  geom_rug(
    sides = "bl", color = IMPRINT_PALETTE[1], alpha = 0.35,
    linewidth = 0.3, length = unit(0.015, "npc")
  ) +
  annotate(
    "label",
    x = min(df[[AD_SPEND]], na.rm = TRUE), y = max(df[[SALES_REVENUE]], na.rm = TRUE),
    label = equation_label, hjust = 0, vjust = 1,
    size = 3.2, color = INK, fill = ELEVATED_BG, linewidth = 0.25, border.colour = INK_SOFT,
    label.padding = unit(0.5, "lines")
  ) +
  labs(
    title = title_text,
    x = AD_SPEND,
    y = SALES_REVENUE
  ) +
  scale_x_continuous(expand = expansion(mult = c(0.02, 0.05))) +
  scale_y_continuous(expand = expansion(mult = c(0.05, 0.1))) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.x = element_blank(),
    panel.grid.major.y = element_line(color = GRID_COLOR, linewidth = 0.3),
    panel.grid.minor  = element_blank(),
    axis.title        = element_text(color = INK, size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    axis.line         = element_line(color = INK_SOFT),
    plot.title        = element_text(color = INK, size = title_size, face = "bold"),
    panel.border      = element_blank()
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
