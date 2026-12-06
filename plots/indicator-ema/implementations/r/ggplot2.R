#' anyplot.ai
#' indicator-ema: Exponential Moving Average (EMA) Indicator Chart
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(scales)
library(tidyr)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)

# Imprint palette
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
DATE      <- "Date"      # role: date
CLOSE     <- "Price"     # role: close
EMA_SHORT <- "EMA (12)"  # role: ema_short
EMA_LONG  <- "EMA (26)"  # role: ema_long

# Data: replace this block with your own table, for example df <- read.csv("prices.csv", check.names = FALSE)
set.seed(42)
n_days <- 180
price  <- 150 * cumprod(1 + rnorm(n_days, mean = 0.0005, sd = 0.018))
k12    <- 2 / (12 + 1)
k26    <- 2 / (26 + 1)
df <- tibble::tibble(
    !!DATE      := seq.Date(as.Date("2024-01-02"), by = "day", length.out = n_days),
    !!CLOSE     := price,
    !!EMA_SHORT := Reduce(function(e, x) x * k12 + e * (1 - k12), price, accumulate = TRUE),
    !!EMA_LONG  := Reduce(function(e, x) x * k26 + e * (1 - k26), price, accumulate = TRUE)
)

# Plot: reads only df and the constants above
series_names <- c(CLOSE, EMA_SHORT, EMA_LONG)

# Crossovers: real sign changes of short minus long (zero at the shared start is skipped)
gap        <- sign(df[[EMA_SHORT]] - df[[EMA_LONG]])
nonzero    <- which(gap != 0)
cross_idx  <- nonzero[-1][diff(gap[nonzero]) != 0]
crossovers <- df[cross_idx, , drop = FALSE]

df_long <- pivot_longer(df, cols = all_of(series_names),
                        names_to = "series", values_to = "value")
df_long$series <- factor(df_long$series, levels = series_names)

p <- ggplot(df_long, aes(x = .data[[DATE]], y = value, color = series)) +
    geom_vline(data = crossovers, aes(xintercept = .data[[DATE]]),
               color = INK_SOFT, linetype = "dashed",
               linewidth = 0.3, alpha = 0.5) +
    geom_line(aes(linewidth = series, alpha = series)) +
    geom_point(data = crossovers, aes(x = .data[[DATE]], y = .data[[EMA_SHORT]]),
               shape = 21, size = 2.5, fill = PAGE_BG,
               color = IMPRINT_PALETTE[2], stroke = 1.0,
               inherit.aes = FALSE) +
    scale_color_manual(name = NULL, values = setNames(IMPRINT_PALETTE[seq_along(series_names)], series_names)) +
    scale_linewidth_manual(
        values = setNames(c(1.0, 0.75, 0.75), series_names),
        guide  = "none") +
    scale_alpha_manual(
        values = setNames(c(0.80, 1.0, 1.0), series_names),
        guide  = "none") +
    scale_x_date(date_labels = "%b %Y", date_breaks = "2 months") +
    scale_y_continuous(labels = dollar_format()) +
    labs(
        title = "Tech Stock EMA · indicator-ema · r · ggplot2 · anyplot.ai",
        x     = DATE,
        y     = "Closing Price (USD)"
    ) +
    theme_minimal(base_size = 8) +
    theme(
        plot.background    = element_rect(fill = PAGE_BG,     color = PAGE_BG),
        panel.background   = element_rect(fill = PAGE_BG,     color = NA),
        panel.grid.major.y = element_line(color = GRID,       linewidth = 0.3),
        panel.grid.major.x = element_blank(),
        panel.grid.minor   = element_blank(),
        panel.border       = element_blank(),
        axis.title         = element_text(color = INK,        size = 10),
        axis.text          = element_text(color = INK_SOFT,   size = 8),
        axis.line          = element_line(color = INK_SOFT,   linewidth = 0.5),
        plot.title         = element_text(color = INK,        size = 12, face = "bold"),
        legend.background  = element_rect(fill = ELEVATED_BG, color = INK_SOFT),
        legend.text        = element_text(color = INK_SOFT,   size = 8),
        legend.key         = element_rect(fill = ELEVATED_BG, color = NA),
        legend.position    = "bottom",
        plot.margin        = margin(10, 10, 10, 10, unit = "pt")
    )

ggsave(
    filename = sprintf("plot-%s.png", THEME),
    plot     = p,
    device   = ragg::agg_png,
    width    = 8,
    height   = 4.5,
    units    = "in",
    dpi      = 400
)
