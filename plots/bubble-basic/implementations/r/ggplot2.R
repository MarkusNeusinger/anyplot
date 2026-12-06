#' anyplot.ai
#' bubble-basic: Basic Bubble Chart
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 86/100 | Updated: 2026-12-06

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
GRID        <- if (THEME == "light") "#D3D1CA" else "#3A3A37"

# Imprint palette: all eight positions, in canonical order
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
SATISFACTION <- "Customer Satisfaction Score (0-100)"  # role: x
PRICE        <- "Average Retail Price"                 # role: y
SALES        <- "Monthly Sales Volume (K units)"       # role: size
CATEGORY     <- "Product Category"                     # role: extra

# Data: replace this block with your own table, for example df <- read.csv("products.csv", check.names = FALSE)
set.seed(42)
category_params <- tibble::tibble(
    category      = c("Consumer Electronics", "Apparel & Footwear", "Home & Kitchen", "Beauty & Personal Care", "Sporting Goods"),
    quality_mu    = c(74, 66, 79, 84, 70),
    quality_sd    = c(8, 9, 7, 6, 8),
    price_mu      = c(280, 52, 90, 36, 130),
    price_sd      = c(70, 10, 22, 7, 35),
    sales_meanlog = log(c(22, 68, 40, 75, 30)),
    sales_sd      = c(0.30, 0.28, 0.32, 0.28, 0.32)
)
row_params <- category_params[rep(seq_len(nrow(category_params)), each = 22), ]
n_total <- nrow(row_params)
df <- tibble::tibble(
    !!CATEGORY     := row_params$category,
    !!SATISFACTION := pmin(98, pmax(35, rnorm(n_total, mean = row_params$quality_mu, sd = row_params$quality_sd))),
    !!PRICE        := pmin(650, pmax(22, rnorm(n_total, mean = row_params$price_mu, sd = row_params$price_sd))),
    !!SALES        := pmin(100, pmax(10, rlnorm(n_total, meanlog = row_params$sales_meanlog, sdlog = row_params$sales_sd)))
)

# Plot: reads only df and the constants above
# Largest bubbles are drawn first so smaller ones stay visible on top.
df <- df |>
    mutate(across(all_of(CATEGORY), \(v) factor(v, levels = unique(v)))) |>
    arrange(desc(.data[[SALES]]))

# Size domain floored just below the observed minimum: strictly area-true,
# but the smallest bubbles keep a visible presence.
size_limits <- c(min(df[[SALES]], na.rm = TRUE) * 0.75, max(df[[SALES]], na.rm = TRUE))

p <- ggplot(df, aes(
    x    = .data[[SATISFACTION]],
    y    = .data[[PRICE]],
    size = .data[[SALES]],
    fill = .data[[CATEGORY]]
)) +
    geom_point(shape = 21, color = PAGE_BG, alpha = 0.55, stroke = 1.0) +
    scale_x_continuous(expand = expansion(mult = c(0.08, 0.06))) +
    scale_y_continuous(labels = label_dollar(), expand = expansion(mult = c(0.08, 0.08))) +
    scale_size_area(max_size = 13, limits = size_limits, breaks = pretty_breaks(n = 4)) +
    # Slot 5 (matte red) stays reserved for bad/loss/error, so categories skip it.
    scale_fill_manual(values = rep_len(IMPRINT_PALETTE[-5], nlevels(df[[CATEGORY]]))) +
    labs(
        title    = "bubble-basic · r · ggplot2 · anyplot.ai",
        subtitle = "Bubble size encodes monthly sales volume",
        x        = SATISFACTION,
        y        = PRICE,
        size     = SALES,
        fill     = CATEGORY
    ) +
    guides(
        fill = guide_legend(order = 1, override.aes = list(size = 4, alpha = 0.9)),
        size = guide_legend(order = 2, override.aes = list(fill = INK_SOFT, color = PAGE_BG, alpha = 0.6))
    ) +
    theme_minimal(base_size = 8) +
    theme(
        plot.background    = element_rect(fill = PAGE_BG,     color = PAGE_BG),
        panel.background   = element_rect(fill = PAGE_BG,     color = NA),
        panel.grid.major   = element_line(color = GRID,       linewidth = 0.25),
        panel.grid.minor   = element_blank(),
        axis.title         = element_text(color = INK,        size = 10),
        axis.text          = element_text(color = INK_SOFT,   size = 8),
        plot.title         = element_text(color = INK,        size = 12),
        plot.subtitle      = element_text(color = INK_SOFT,   size = 9, margin = margin(b = 8)),
        legend.background  = element_rect(fill = ELEVATED_BG, color = NA),
        legend.text        = element_text(color = INK_SOFT,   size = 8),
        legend.title       = element_text(color = INK,        size = 10),
        legend.key         = element_rect(fill = NA,          color = NA),
        legend.key.size    = unit(0.35, "cm"),
        legend.key.spacing.y = unit(1, "pt"),
        legend.spacing.y   = unit(2, "pt"),
        legend.box.just    = "left",
        legend.justification = "center",
        legend.margin      = margin(4, 6, 4, 6),
        legend.box.spacing = unit(6, "pt"),
        plot.margin        = margin(12, 12, 10, 10)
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
