#' anyplot.ai
#' barcode-ean13: EAN-13 Barcode
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(ragg)

THEME    <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG  <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK      <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
# The symbol sits on a light tile with near-black bars in both themes, so a reader can scan it
TILE_BG  <- "#FAF8F1"
BAR_INK  <- "#1A1A17"

# EAN-13 encoding tables
L_CODES <- list(
    "0" = c(0,0,0,1,1,0,1), "1" = c(0,0,1,1,0,0,1),
    "2" = c(0,0,1,0,0,1,1), "3" = c(0,1,1,1,1,0,1),
    "4" = c(0,1,0,0,0,1,1), "5" = c(0,1,1,0,0,0,1),
    "6" = c(0,1,0,1,1,1,1), "7" = c(0,1,1,1,0,1,1),
    "8" = c(0,1,1,0,1,1,1), "9" = c(0,0,0,1,0,1,1)
)
G_CODES <- list(
    "0" = c(0,1,0,0,1,1,1), "1" = c(0,1,1,0,0,1,1),
    "2" = c(0,0,1,1,0,1,1), "3" = c(0,1,0,0,0,0,1),
    "4" = c(0,0,1,1,1,0,1), "5" = c(0,1,1,1,0,0,1),
    "6" = c(0,0,0,0,1,0,1), "7" = c(0,0,1,0,0,0,1),
    "8" = c(0,0,0,1,0,0,1), "9" = c(0,0,1,0,1,1,1)
)
R_CODES <- list(
    "0" = c(1,1,1,0,0,1,0), "1" = c(1,1,0,0,1,1,0),
    "2" = c(1,1,0,1,1,0,0), "3" = c(1,0,0,0,0,1,0),
    "4" = c(1,0,1,1,1,0,0), "5" = c(1,0,0,1,1,1,0),
    "6" = c(1,0,1,0,0,0,0), "7" = c(1,0,0,0,1,0,0),
    "8" = c(1,0,0,1,0,0,0), "9" = c(1,1,1,0,1,0,0)
)
# Parity pattern per first digit: 0 = L-code, 1 = G-code
PARITY <- list(
    "0" = c(0,0,0,0,0,0), "1" = c(0,0,1,0,1,1),
    "2" = c(0,0,1,1,0,1), "3" = c(0,0,1,1,1,0),
    "4" = c(0,1,0,0,1,1), "5" = c(0,1,1,0,0,1),
    "6" = c(0,1,1,1,0,0), "7" = c(0,1,0,1,0,1),
    "8" = c(0,1,0,1,1,0), "9" = c(0,1,1,0,1,0)
)

# Constants
CODE_LEN <- 13L   # digits of a full EAN-13 code, check digit included

# Columns: set these to your table's column names
CODE <- "Code"  # role: code

# Data: replace this block with your own table (12 or 13 digits; a 12-digit code gets its check digit)
df <- tibble::tibble(
    !!CODE := "4006381333931"   # German product (Leifheit AG)
)

# Plot: reads only df and the constants above
digits <- as.integer(strsplit(df[[CODE]][1], "")[[1]])
if (length(digits) < CODE_LEN) {
    s <- sum(digits[c(1, 3, 5, 7, 9, 11)]) + 3L * sum(digits[c(2, 4, 6, 8, 10, 12)])
    digits <- c(digits, (10L - s %% 10L) %% 10L)
}
parity <- PARITY[[as.character(digits[1])]]
bits <- c(1L, 0L, 1L)                                # start guard (101)
for (i in seq_len(6L)) {
    ch   <- as.character(digits[i + 1L])
    bits <- c(bits, if (parity[i] == 0L) L_CODES[[ch]] else G_CODES[[ch]])
}
bits <- c(bits, 0L, 1L, 0L, 1L, 0L)                  # center guard (01010)
for (i in seq_len(6L)) {
    bits <- c(bits, R_CODES[[as.character(digits[i + 7L])]])
}
bits <- c(bits, 1L, 0L, 1L)                          # end guard (101)

n_mod     <- length(bits)   # 95 modules
quiet_l   <- 11L   # left quiet zone in modules (spec minimum)
quiet_r   <- 7L    # right quiet zone in modules (spec minimum)
bar_h     <- 40    # bar height in module units
guard_ext <- 3     # guard bar descender below y = 0

pos      <- which(bits == 1L) - 1L   # 0-indexed bar modules
is_guard <- pos %in% c(0L:2L, 45L:49L, (n_mod - 3L):(n_mod - 1L))
bar_df <- data.frame(
    xmin = quiet_l + pos,
    xmax = quiet_l + pos + 1L,
    ymin = ifelse(is_guard, -guard_ext, 0),
    ymax = bar_h
)

total_w <- quiet_l + n_mod + quiet_r

# Human-readable digit x-coordinates (module units)
x_first <- quiet_l / 2                                    # first digit outside left guard
x_left  <- quiet_l + 3L + (0L:5L) * 7L + 3.5            # left group: 6 digits
x_right <- quiet_l + 3L + 42L + 5L + (0L:5L) * 7L + 3.5 # right group: 6 digits

digit_df <- data.frame(
    x     = c(x_first, x_left, x_right),
    y     = rep(-guard_ext - 2.5, length(digits)),
    label = as.character(digits)
)

# Structural bracket geometry (module-unit coordinates)
# Left group  occupies modules 3-44, right group modules 50-91
left_x1  <- quiet_l + 3L;  left_x2  <- quiet_l + 45L
right_x1 <- quiet_l + 50L; right_x2 <- quiet_l + 92L
brk_y    <- bar_h + 8                               # bracket line y
lbl_y    <- bar_h + 14                              # label y (above bracket)
tick_h   <- 2                                       # bracket tick descent

subtitle <- sprintf("EAN-13 · %s · GS1 prefix %s (Germany) · check digit: %d",
                    paste(digits, collapse = ""), paste(digits[1:3], collapse = ""), digits[13])

tile_df <- data.frame(xmin = 0, xmax = total_w, ymin = -guard_ext - 9, ymax = bar_h + 3)

p <- ggplot() +
    # Light tile with the quiet zones
    geom_rect(
        data = tile_df,
        aes(xmin = xmin, xmax = xmax, ymin = ymin, ymax = ymax),
        fill = TILE_BG, color = NA
    ) +
    # Barcode bars
    geom_rect(
        data = bar_df,
        aes(xmin = xmin, xmax = xmax, ymin = ymin, ymax = ymax),
        fill = BAR_INK, color = NA
    ) +
    # Human-readable digits (increased size for readability at mobile widths)
    geom_text(
        data = digit_df,
        aes(x = x, y = y, label = label),
        color = BAR_INK, size = 4.5, vjust = 1, family = "sans"
    ) +
    # Left group bracket: horizontal bar + end ticks
    annotate("segment",
             x = left_x1, xend = left_x2, y = brk_y, yend = brk_y,
             color = INK_SOFT, linewidth = 0.4) +
    annotate("segment",
             x = left_x1, xend = left_x1, y = brk_y - tick_h, yend = brk_y,
             color = INK_SOFT, linewidth = 0.4) +
    annotate("segment",
             x = left_x2, xend = left_x2, y = brk_y - tick_h, yend = brk_y,
             color = INK_SOFT, linewidth = 0.4) +
    annotate("text",
             x = (left_x1 + left_x2) / 2, y = lbl_y,
             label = "Country · Manufacturer",
             color = INK_SOFT, size = 3.0, hjust = 0.5, family = "sans") +
    # Right group bracket: horizontal bar + end ticks
    annotate("segment",
             x = right_x1, xend = right_x2, y = brk_y, yend = brk_y,
             color = INK_SOFT, linewidth = 0.4) +
    annotate("segment",
             x = right_x1, xend = right_x1, y = brk_y - tick_h, yend = brk_y,
             color = INK_SOFT, linewidth = 0.4) +
    annotate("segment",
             x = right_x2, xend = right_x2, y = brk_y - tick_h, yend = brk_y,
             color = INK_SOFT, linewidth = 0.4) +
    annotate("text",
             x = (right_x1 + right_x2) / 2, y = lbl_y,
             label = "Product · Check digit",
             color = INK_SOFT, size = 3.0, hjust = 0.5, family = "sans") +
    scale_x_continuous(limits = c(0, total_w), expand = expansion(add = c(1, 1))) +
    scale_y_continuous(limits = c(-guard_ext - 13, bar_h + 20), expand = c(0, 0)) +
    labs(
        title    = "barcode-ean13 · r · ggplot2 · anyplot.ai",
        subtitle = subtitle
    ) +
    theme_void() +
    theme(
        plot.background  = element_rect(fill = PAGE_BG, color = PAGE_BG),
        panel.background = element_rect(fill = PAGE_BG, color = NA),
        plot.title       = element_text(
            color = INK, size = 12, hjust = 0.5,
            margin = margin(t = 15, b = 4)
        ),
        plot.subtitle    = element_text(
            color = INK_SOFT, size = 8, hjust = 0.5,
            margin = margin(b = 12)
        ),
        plot.margin = margin(10, 60, 10, 60)
    )

# --- Save ---
ggsave(
    filename = sprintf("plot-%s.png", THEME),
    plot     = p,
    device   = ragg::agg_png,
    width    = 8,
    height   = 4.5,
    units    = "in",
    dpi      = 400
)
