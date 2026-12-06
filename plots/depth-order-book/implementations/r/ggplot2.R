#' anyplot.ai
#' depth-order-book: Order Book Depth Chart
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-06-15

library(ggplot2)
library(scales)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)

# Imprint palette — semantic: green = bids (buy), red = asks (sell)
BID_COLOR <- "#009E73"  # Imprint position 1 (brand green)
ASK_COLOR <- "#AE3030"  # Imprint position 5 (semantic: sell/loss)

# Columns: set these to your table's column names
PRICE      <- "Price (USD)"               # role: price
QUANTITY   <- "Order size (BTC)"          # role: quantity
SIDE       <- "Side"                      # role: side
CUMULATIVE <- "Cumulative Volume (BTC)"   # derived: running sum of quantity per side

# Constants
BID_LABEL <- "Bid (Buy)"
ASK_LABEL <- "Ask (Sell)"

# Data: replace this block with your own table, for example df <- read.csv("book.csv", check.names = FALSE)
set.seed(42)
mid_price   <- 60000   # BTC/USD snapshot
half_spread <- 5       # $10 total spread
n_levels    <- 50
tick_size   <- 5       # $5 between price levels
level       <- seq_len(n_levels) - 1  # 0 = best price, nearest the mid

# Order sizes with a mild trend (deeper levels rest more liquidity)
qty_trend <- 1 + level * 0.04
bid_qtys  <- rlnorm(n_levels, meanlog = 1.5, sdlog = 0.5) * qty_trend
ask_qtys  <- rlnorm(n_levels, meanlog = 1.5, sdlog = 0.5) * qty_trend

# Liquidity walls: large resting orders that act as support / resistance
bid_qtys[12] <- bid_qtys[12] * 7
ask_qtys[18] <- ask_qtys[18] * 5

# Rows run from the best price outward; cumulative volume is summed per side
df <- tibble::tibble(
    !!PRICE      := c(mid_price - half_spread - level * tick_size,
                      mid_price + half_spread + level * tick_size),
    !!SIDE       := rep(c(BID_LABEL, ASK_LABEL), each = n_levels),
    !!QUANTITY   := c(bid_qtys, ask_qtys),
    !!CUMULATIVE := c(cumsum(bid_qtys), cumsum(ask_qtys))
)

# Plot: reads only df and the constants above
df[[SIDE]] <- factor(df[[SIDE]], levels = unique(df[[SIDE]]))

# Step outline of one side, as (x, y) vertices; closed = TRUE adds the base for the fill
step_path <- function(d, closed = FALSE) {
    n  <- nrow(d)
    xs <- rep(d[[PRICE]], each = 2)
    ys <- c(0, rep(d[[CUMULATIVE]], each = 2))[seq_len(2 * n)]
    if (closed) {
        xs <- c(xs, d[[PRICE]][n], d[[PRICE]][1])
        ys <- c(ys, 0, 0)
    }
    data.frame(x = xs, y = ys, side = d[[SIDE]][1])
}

by_side <- split(df, df[[SIDE]])
outline <- do.call(rbind, lapply(by_side, step_path))
filled  <- do.call(rbind, lapply(by_side, step_path, closed = TRUE))

bid_best   <- max(df[[PRICE]][df[[SIDE]] == BID_LABEL])
ask_best   <- min(df[[PRICE]][df[[SIDE]] == ASK_LABEL])
mid        <- (bid_best + ask_best) / 2
max_cum    <- max(df[[CUMULATIVE]], na.rm = TRUE)
label_text <- sprintf("Mid: $%s\nSpread: $%s",
                      format(mid, big.mark = ",", scientific = FALSE),
                      format(ask_best - bid_best, big.mark = ",", scientific = FALSE))

plot_title <- "BTC/USD Order Book · depth-order-book · r · ggplot2 · anyplot.ai"
title_size <- max(8, round(12 * 67 / max(nchar(plot_title), 67)))

SIDE_COLORS <- setNames(c(BID_COLOR, ASK_COLOR), c(BID_LABEL, ASK_LABEL))

p <- ggplot() +
    geom_polygon(
        data  = filled,
        aes(x = x, y = y, fill = side, group = side),
        color = NA, alpha = 0.4
    ) +
    geom_path(
        data = outline,
        aes(x = x, y = y, color = side, group = side),
        linewidth = 0.85
    ) +
    geom_vline(
        xintercept = mid,
        linetype = "dashed", color = INK_SOFT, linewidth = 0.5
    ) +
    annotate(
        "label",
        x = mid, y = max_cum * 0.88,
        label = label_text, color = INK, size = 3.5,
        hjust = 0.5, lineheight = 1.3,
        fill = ELEVATED_BG, linewidth = 0.25, border.colour = INK_SOFT
    ) +
    scale_fill_manual(
        name   = NULL,
        values = SIDE_COLORS,
        guide  = guide_legend(override.aes = list(alpha = 0.7))
    ) +
    scale_color_manual(
        name   = NULL,
        values = SIDE_COLORS,
        guide  = "none"
    ) +
    scale_x_continuous(
        labels = label_dollar(accuracy = 1),
        breaks = breaks_pretty(n = 6),
        expand = expansion(mult = 0.01)
    ) +
    scale_y_continuous(
        labels = label_comma(accuracy = 1),
        limits = c(0, max_cum * 1.12),
        expand = expansion(mult = c(0, 0))
    ) +
    labs(
        title = plot_title,
        x     = PRICE,
        y     = CUMULATIVE
    ) +
    theme_minimal(base_size = 8) +
    theme(
        plot.background   = element_rect(fill = PAGE_BG,  color = PAGE_BG),
        panel.background  = element_rect(fill = PAGE_BG,  color = NA),
        panel.grid.major  = element_line(color = GRID, linewidth = 0.3),
        panel.grid.minor  = element_blank(),
        panel.border      = element_blank(),
        axis.line         = element_line(color = INK_SOFT, linewidth = 0.4),
        axis.title        = element_text(color = INK,      size = 10),
        axis.text         = element_text(color = INK_SOFT, size = 8),
        axis.text.x       = element_text(color = INK_SOFT, size = 8,
                                         angle = 30, hjust = 1, vjust = 1),
        plot.title        = element_text(color = INK, size = title_size,
                                         face = "bold", margin = margin(b = 8)),
        legend.background = element_rect(fill = ELEVATED_BG, color = NA),
        legend.text       = element_text(color = INK_SOFT, size = 8),
        legend.key        = element_rect(fill = NA, color = NA),
        plot.margin       = margin(t = 12, r = 16, b = 8, l = 8)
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
