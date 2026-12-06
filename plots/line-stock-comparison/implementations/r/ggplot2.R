#' anyplot.ai
#' line-stock-comparison: Stock Price Comparison Chart
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-11-26

library(ggplot2)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
# embed alpha into hex — ggplot2 element_line lacks alpha parameter
GRID_COLOR  <- adjustcolor(INK_SOFT, alpha.f = if (THEME == "dark") 0.22 else 0.35)

# Imprint palette: all eight positions, one per series in order
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
REBASE_BASE <- 100  # every series starts here

# Columns: set these to your table's column names
DATE   <- "Date"                        # role: date
SYMBOL <- "Symbol"                      # role: symbol
PRICE  <- "Adjusted close (price)"      # role: price

# Data: replace this block with your own table, for example df <- read.csv("prices.csv", check.names = FALSE)
set.seed(42)
all_dates     <- seq(as.Date("2023-01-03"), by = "day", length.out = 400)
trading_dates <- all_dates[!weekdays(all_dates) %in% c("Saturday", "Sunday")]
trading_dates <- trading_dates[1:252]

tickers     <- c("NOVA", "MERI", "ORCH", "IDXF")  # fictional symbols; IDXF is a fictional index
start_price <- c(185, 142, 96, 4300)
mu          <- c(0.0020, 0.0007, 0.0005, 0.0003)
sigma       <- c(0.028,  0.015,  0.012,  0.008)

prices_list <- lapply(seq_along(tickers), function(i) {
    returns <- rnorm(length(trading_dates) - 1, mean = mu[i], sd = sigma[i])
    tibble::tibble(
        !!DATE   := trading_dates,
        !!SYMBOL := tickers[i],
        !!PRICE  := start_price[i] * cumprod(c(1.0, exp(returns)))
    )
})
df <- do.call(rbind, prices_list)

# Plot: reads only df and the constants above
df[[SYMBOL]] <- factor(df[[SYMBOL]], levels = unique(df[[SYMBOL]]))
symbols      <- levels(df[[SYMBOL]])

# Rebase each series to REBASE_BASE at its first date
REBASED <- "Rebased price (start = 100)"
df[[REBASED]] <- ave(df[[PRICE]], df[[SYMBOL]], FUN = function(v) v / v[1] * REBASE_BASE)

# End-of-line label positions — last observation per symbol
last_pts <- do.call(rbind, lapply(symbols, function(s) {
    sub_df <- df[df[[SYMBOL]] == s, ]
    sub_df[nrow(sub_df), ]
}))

# Fictional market events, placed by their date; label row sits in headroom above the data
events <- tibble::tibble(
    label = c("Banking Stress", "Tech Rally", "Rates Peak"),
    date  = as.Date(c("2023-03-11", "2023-05-24", "2023-10-26")),
    color = c("#AE3030", IMPRINT_PALETTE[1], INK_SOFT)
)
stress_region <- tibble::tibble(
    xmin = as.Date("2023-03-06"), xmax = as.Date("2023-03-17"),
    ymin = -Inf, ymax = Inf
)

data_range <- range(df[[REBASED]], na.rm = TRUE)
span       <- diff(data_range)
label_y    <- data_range[2] + 0.12 * span
top_y      <- data_range[2] + 0.18 * span

# Theme composition as named object — idiomatic ggplot2 pattern
anyplot_theme <- theme_minimal(base_size = 8) +
    theme(
        plot.background       = element_rect(fill = PAGE_BG, color = PAGE_BG),
        panel.background      = element_rect(fill = PAGE_BG, color = NA),
        panel.grid.major      = element_line(color = GRID_COLOR, linewidth = 0.18),
        panel.grid.minor      = element_blank(),
        panel.border          = element_blank(),
        axis.line             = element_line(color = INK_SOFT, linewidth = 0.35),
        axis.title            = element_text(color = INK, size = 10),
        axis.text             = element_text(color = INK_SOFT, size = 8),
        axis.text.x           = element_text(angle = 30, hjust = 1),
        plot.title            = element_text(color = INK, size = 12, margin = margin(b = 2)),
        plot.subtitle         = element_text(color = INK_SOFT, size = 8.5,
                                              margin = margin(b = 8)),
        legend.background     = element_rect(fill = ELEVATED_BG, color = NA),
        legend.box.background = element_blank(),
        legend.text           = element_text(color = INK_SOFT, size = 8),
        legend.title          = element_text(color = INK, size = 10),
        legend.position       = "top",
        legend.justification  = "left",
        legend.direction      = "horizontal",
        plot.margin           = margin(12, 60, 12, 12)
    )

p <- ggplot(df, aes(x = .data[[DATE]], y = .data[[REBASED]], color = .data[[SYMBOL]])) +
    # Banking stress period — shaded rect behind the lines
    geom_rect(
        data = stress_region,
        aes(xmin = xmin, xmax = xmax, ymin = ymin, ymax = ymax),
        fill = "#AE3030", alpha = 0.07,
        inherit.aes = FALSE
    ) +
    # Reference line at the common base
    geom_hline(yintercept = REBASE_BASE, color = INK_SOFT, linewidth = 0.5,
               linetype = "dashed") +
    # Event marker lines
    geom_vline(xintercept = events$date[-1],
               color = INK_SOFT, linewidth = 0.35, linetype = "dotted") +
    # Stock lines
    geom_line(linewidth = 1.1, alpha = 0.92) +
    # End-of-line ticker labels — coord_cartesian(clip="off") lets them render outside panel
    geom_text(
        data = last_pts,
        aes(x = .data[[DATE]], y = .data[[REBASED]], label = .data[[SYMBOL]],
            color = .data[[SYMBOL]]),
        hjust = -0.2, size = 3.2, fontface = "bold",
        show.legend = FALSE
    ) +
    # Styled callout boxes via annotate(geom = "label"), color-coded to their markers
    annotate("label", x = events$date, y = label_y,
             label = events$label, color = events$color,
             fill = ELEVATED_BG, linewidth = 0.15, size = 3.0,
             angle = 0, hjust = 0.5, vjust = 0.5, fontface = "italic") +
    # clip="off" enables end-of-line labels and off-axis annotations outside the panel
    coord_cartesian(ylim = c(NA, top_y), clip = "off") +
    scale_color_manual(values = setNames(IMPRINT_PALETTE[seq_along(symbols)], symbols),
                       name = NULL) +
    scale_x_date(date_labels = "%b '%y", date_breaks = "2 months") +
    labs(
        title    = "line-stock-comparison · r · ggplot2 · anyplot.ai",
        subtitle = "Rebased to 100 at start of 2023  ·  shaded region: banking stress (Mar)",
        x        = DATE,
        y        = REBASED
    ) +
    anyplot_theme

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
