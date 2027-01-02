#' anyplot.ai
#' curve-power-duration: Mean-Maximal Power Duration Curve
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(ragg)

# Theme tokens (Imprint palette — see prompts/default-style-guide.md)
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"

# Imprint palette: position 1 = MMP curve, position 2 = CP model
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# ggplot2 has no alpha on element_line: embed it in the color
GRID_COLOR <- alpha(INK, 0.15)

# Constants
CP          <- 280                                       # critical power (W), the aerobic asymptote
REF_DUR     <- c(5, 60, 300, 1200)                       # reference durations (s)
REF_LABELS  <- c("5 s", "1 min", "5 min", "20 min")
TICK_DUR    <- c(1, 5, 30, 60, 300, 1200, 3600, 18000)   # human-readable x ticks (s)
TICK_LABELS <- c("1 s", "5 s", "30 s", "1 min", "5 min", "20 min", "1 h", "5 h")
MODEL_FROM  <- 45                                        # the CP model is drawn from 45 s on
LBL_MMP     <- "Mean-Maximal Power"
LBL_MODEL   <- "Critical Power Model"

# Columns: set these to your table's column names
DURATION <- "Duration (s)"             # role: duration_s
POWER    <- "Mean-Maximal Power (W)"   # role: power_w
MODEL    <- "CP Model Power (W)"       # role: model_power_w

# Data: replace this block with your own table, for example df <- read.csv("mmp.csv", check.names = FALSE)
set.seed(42)
Wp   <- 20000  # W' anaerobic work capacity (J)
n    <- 45
dur  <- exp(seq(log(1), log(18000), length.out = n))
# Measured curve: log-time interpolation between rider anchors (s -> W), ~1.5 W noise,
# cummin() keeps the curve non-increasing
anchor_dur <- c(1, 5, 30, 60, 120, 300, 1200, 18000)
anchor_pow <- c(1100, 920, 720, 560, 435, 342, 296, 270)
emp  <- cummin(approx(log(anchor_dur), anchor_pow, xout = log(dur))$y + rnorm(n, 0, sd = 1.5))
df <- tibble::tibble(
    !!DURATION := dur,
    !!POWER    := emp,
    # CP model P(t) = CP + W'/t, drawn from 45 s on
    !!MODEL    := ifelse(dur >= MODEL_FROM, CP + Wp / dur, NA_real_)
)

# Plot: reads only df and the constants above
plot_title <- "curve-power-duration · r · ggplot2 · anyplot.ai"
top_power  <- max(df[[POWER]], na.rm = TRUE)
y_low      <- min(c(df[[POWER]], CP), na.rm = TRUE) * 0.9
dots       <- df[seq(1, nrow(df), by = 3), ]

p <- ggplot() +
    # CP asymptote
    geom_hline(yintercept = CP, color = INK_SOFT, linewidth = 0.5, linetype = "dotted") +
    # Reference duration guides
    geom_vline(xintercept = REF_DUR, color = INK_MUTED, linewidth = 0.35,
               linetype = "dashed", alpha = 0.55) +
    # Empirical MMP: solid, primary
    geom_line(
        data = df, linewidth = 1.3,
        aes(x = .data[[DURATION]], y = .data[[POWER]], color = LBL_MMP, linetype = LBL_MMP)
    ) +
    geom_point(
        data = dots, aes(x = .data[[DURATION]], y = .data[[POWER]]),
        color = IMPRINT_PALETTE[1], size = 1.8, alpha = 0.75, show.legend = FALSE
    ) +
    # CP model: dashed, secondary, drawn on top so it stays visible where it meets the MMP line
    geom_line(
        data = df, na.rm = TRUE, linewidth = 1.0,
        aes(x = .data[[DURATION]], y = .data[[MODEL]], color = LBL_MODEL, linetype = LBL_MODEL)
    ) +
    annotate("text", x = REF_DUR, y = top_power * 1.07, label = REF_LABELS,
             color = INK_MUTED, size = 3.0, hjust = -0.12, vjust = 1) +
    annotate("text", x = min(df[[DURATION]]) * 1.5, y = CP + top_power * 0.03, label = sprintf("CP = %d W", CP),
             color = INK_SOFT, size = 3.0, hjust = 0, fontface = "italic") +
    scale_color_manual(
        values = setNames(c(IMPRINT_PALETTE[1], IMPRINT_PALETTE[2]), c(LBL_MMP, LBL_MODEL)),
        limits = c(LBL_MMP, LBL_MODEL), name = NULL
    ) +
    scale_linetype_manual(
        values = setNames(c("solid", "dashed"), c(LBL_MMP, LBL_MODEL)),
        limits = c(LBL_MMP, LBL_MODEL), name = NULL, guide = "none"
    ) +
    guides(color = guide_legend(
        override.aes = list(linetype = c("solid", "dashed"), linewidth = c(1.3, 1.0))
    )) +
    scale_x_log10(
        limits = range(df[[DURATION]]),
        breaks = TICK_DUR,
        labels = TICK_LABELS,
        expand = expansion(mult = c(0.02, 0.04))
    ) +
    scale_y_continuous(
        limits = c(y_low, top_power * 1.1),
        labels = function(x) paste0(x, " W"),
        expand = expansion(mult = c(0.02, 0.02))
    ) +
    labs(title = plot_title, x = DURATION, y = POWER) +
    theme_minimal(base_size = 8) +
    theme(
        plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
        panel.background  = element_rect(fill = PAGE_BG, color = NA),
        panel.grid.major  = element_line(color = GRID_COLOR, linewidth = 0.3),
        panel.grid.minor  = element_blank(),
        panel.border      = element_blank(),
        axis.line         = element_line(color = INK_SOFT, linewidth = 0.4),
        axis.ticks        = element_line(color = INK_SOFT, linewidth = 0.3),
        axis.ticks.length = unit(3, "pt"),
        axis.title        = element_text(color = INK,      size = 10),
        axis.text         = element_text(color = INK_SOFT, size = 8),
        plot.title        = element_text(color = INK,      size = 12, face = "bold",
                                         margin = margin(b = 8)),
        legend.background = element_rect(fill = ELEVATED_BG, color = NA),
        legend.text       = element_text(color = INK_SOFT, size = 8),
        legend.key.width  = unit(1.4, "cm"),
        legend.position   = "bottom",
        legend.margin     = margin(t = 4, b = 4, l = 6, r = 6),
        plot.margin       = margin(t = 12, r = 20, b = 8, l = 10)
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
