#' anyplot.ai
#' bar-stacked-percent: 100% Stacked Bar Chart
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-08-18

library(ggplot2)
library(dplyr)
library(scales)
library(ragg)

# --- Theme tokens ------------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint palette — categorical, theme-independent
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Fixed (theme-independent) label inks, chosen per segment fill's own
# luminance so percentage labels stay legible regardless of page theme.
LABEL_DARK  <- "#1A1A17"
LABEL_LIGHT <- "#FFFDF6"

# Columns: set these to your table's column names
FISCAL_YEAR <- "Fiscal Year"           # role: category
COMPONENT   <- "Spend Category"        # role: component
SPEND       <- "Spend (million USD)"  # role: value

# Data: replace this block with your own table, for example df <- read.csv("spend.csv", check.names = FALSE)
set.seed(42)
fiscal_years <- c("FY2021", "FY2022", "FY2023", "FY2024", "FY2025")
categories   <- c("Compute", "Storage", "Networking", "Support & Security")
base_spend   <- c(24, 12, 7, 5)
compute_growth <- c(0, 4, 9, 15, 22)  # AI-driven compute demand outpaces other spend
grid <- expand.grid(year = fiscal_years, comp = categories, stringsAsFactors = FALSE)
df <- tibble::tibble(
  !!FISCAL_YEAR := grid$year,
  !!COMPONENT   := grid$comp,
  !!SPEND       := base_spend[match(grid$comp, categories)] +
    ifelse(grid$comp == categories[1], compute_growth[match(grid$year, fiscal_years)], 0) +
    round(rnorm(nrow(grid), mean = 0, sd = 1.4), 1)
)

# Plot: reads only df and the constants above
df <- df |>
  mutate(across(all_of(c(FISCAL_YEAR, COMPONENT)), \(v) factor(v, levels = unique(v)))) |>
  group_by(.data[[FISCAL_YEAR]]) |>
  mutate(share = .data[[SPEND]] / sum(.data[[SPEND]])) |>
  ungroup() |>
  mutate(label_text = ifelse(share >= 0.05, sprintf("%.0f%%", share * 100), ""))

# Label ink per component: dark on light fills, light on dark fills
fill_cols  <- IMPRINT_PALETTE[seq_len(nlevels(df[[COMPONENT]]))]
fill_lum   <- apply(col2rgb(fill_cols) / 255, 2, function(ch) {
  lin <- ifelse(ch <= 0.03928, ch / 12.92, ((ch + 0.055) / 1.055)^2.4)
  sum(lin * c(0.2126, 0.7152, 0.0722))
})
label_ink  <- setNames(ifelse(fill_lum > 0.2, LABEL_DARK, LABEL_LIGHT), levels(df[[COMPONENT]]))

title_text <- "Cloud Infrastructure Spend Mix · bar-stacked-percent · r · ggplot2 · anyplot.ai"
title_size <- round(12 * min(1, 67 / nchar(title_text)))

p <- ggplot(df, aes(x = .data[[FISCAL_YEAR]], y = .data[[SPEND]], fill = .data[[COMPONENT]])) +
  geom_col(position = "fill", width = 0.65, color = PAGE_BG, linewidth = 1.2) +
  geom_text(
    aes(label = label_text, color = .data[[COMPONENT]]),
    position  = position_fill(vjust = 0.5),
    size      = 3.4,
    fontface  = "bold",
    show.legend = FALSE
  ) +
  scale_y_continuous(labels = percent_format(), expand = c(0, 0)) +
  scale_fill_manual(values = IMPRINT_PALETTE, name = COMPONENT) +
  scale_color_manual(values = label_ink, guide = "none") +
  labs(
    title = title_text,
    x     = FISCAL_YEAR,
    y     = "Share of Annual Cloud Spend"
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background     = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background     = element_rect(fill = PAGE_BG, color = NA),
    panel.grid           = element_blank(),
    axis.line.x          = element_line(color = INK_SOFT, linewidth = 0.4),
    axis.ticks           = element_blank(),
    axis.title           = element_text(color = INK, size = 10),
    axis.text            = element_text(color = INK_SOFT, size = 8),
    plot.title           = element_text(color = INK, size = title_size, margin = margin(b = 14)),
    legend.title         = element_text(color = INK, size = 10),
    legend.text          = element_text(color = INK_SOFT, size = 8),
    legend.key           = element_rect(fill = PAGE_BG, color = NA),
    plot.margin          = margin(t = 16, r = 16, b = 10, l = 10)
  )

# --- Save -----------------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)
