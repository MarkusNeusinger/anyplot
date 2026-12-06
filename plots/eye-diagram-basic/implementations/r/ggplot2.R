#' anyplot.ai
#' eye-diagram-basic: Signal Integrity Eye Diagram
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(ragg)

# Theme tokens (Imprint palette, theme-adaptive chrome)
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)
ANNOT       <- "#AE3030"  # Imprint matte red, eye-height measurement

# Imprint sequential ramp for fields (colored cells that fill the plot)
SEQ_FIELDS <- if (THEME == "light") {
    list(colours = c("#66E2B2", "#009E73", "#024582", "#351E45"), values = c(0, 0.369, 0.803, 1))
} else {
    list(colours = c("#404C02", "#009E73", "#CDD9FF"), values = c(0, 0.487, 1))
}

# Columns: set these to your table's column names
TIME     <- "Time (UI)"      # role: time
VOLTAGE  <- "Voltage (V)"    # role: voltage
TRACE_ID <- "Trace"          # role: trace_id

# Data: replace this block with your own table, for example df <- read.csv("eye.csv", check.names = FALSE)
set.seed(42)
n_bits       <- 500
samp_per_ui  <- 100
noise_sigma  <- 0.05   # Gaussian noise (5% of amplitude)
jitter_sigma <- 0.03   # Timing jitter std dev (3% of UI)
sigmoid_k    <- 18     # Bandwidth-limiting sharpness

# Random bit stream and per-transition jitter
bits  <- sample(c(0L, 1L), n_bits, replace = TRUE)
j_arr <- c(0.0, rnorm(n_bits - 1L, 0.0, jitter_sigma), 0.0)  # one per boundary 0..n_bits

# Vectorized waveform: each sample follows the sigmoid of its nearest bit boundary,
# centred on that boundary (plus jitter), so edges cross in an X
n_total  <- n_bits * samp_per_ui
t_all    <- (seq_len(n_total) - 0.5) / samp_per_ui
bnd      <- round(t_all)                      # nearest boundary, 0..n_bits
bits_pad <- c(bits[1L], bits, bits[n_bits])   # level before / after each boundary
prev_lvl <- bits_pad[bnd + 1L]
next_lvl <- bits_pad[bnd + 2L]
sig_s    <- 1.0 / (1.0 + exp(-(t_all - bnd - j_arr[bnd + 1L]) * sigmoid_k))
v_sig    <- prev_lvl + (next_lvl - prev_lvl) * sig_s
v_sig    <- v_sig + rnorm(n_total, 0.0, noise_sigma)

# Fold the waveform into 2-UI traces, one per bit boundary
window_sz <- 2L * samp_per_ui
n_traces  <- n_bits - 2L
t_axis    <- seq(0.0, 2.0, length.out = window_sz + 1L)[-1L]
start_idx <- (seq_len(n_traces) - 1L) * samp_per_ui + 1L
samp_mat  <- outer(0L:(window_sz - 1L), start_idx, `+`)
df <- tibble::tibble(
    !!TIME     := rep(t_axis, n_traces),
    !!VOLTAGE  := v_sig[as.vector(samp_mat)],
    !!TRACE_ID := rep(seq_len(n_traces), each = window_sz)
)

# Plot: reads only df and the constants above
# 2D density grid: vectorised findInterval + tabulate -> geom_raster
n_bins_x <- 200
n_bins_y <- 150
t_rng    <- range(df[[TIME]], na.rm = TRUE)
t_span   <- diff(t_rng)
v_rng    <- range(df[[VOLTAGE]], na.rm = TRUE)
t_breaks <- seq(t_rng[1], t_rng[2], length.out = n_bins_x + 1L)
v_breaks <- seq(v_rng[1], v_rng[2], length.out = n_bins_y + 1L)
t_mids   <- (t_breaks[-1L] + t_breaks[-length(t_breaks)]) / 2
v_mids   <- (v_breaks[-1L] + v_breaks[-length(v_breaks)]) / 2

t_bin_idx <- pmin(pmax(findInterval(df[[TIME]],    t_breaks), 1L), n_bins_x)
v_bin_idx <- pmin(pmax(findInterval(df[[VOLTAGE]], v_breaks), 1L), n_bins_y)
count_vec <- tabulate((t_bin_idx - 1L) * n_bins_y + v_bin_idx, nbins = n_bins_x * n_bins_y)

# Full rectangular grid for geom_raster; empty cells are NA so the scale maps
# them to PAGE_BG and the eye opening shows through
raster_df <- data.frame(
    x       = rep(t_mids, each = n_bins_y),
    y       = rep(v_mids, times = n_bins_x),
    density = ifelse(count_vec > 0L, count_vec, NA_integer_)
)

# Eye height at the centre of the second eye (75 % of the window)
at_center  <- which(df[[TIME]] >= t_rng[1] + 0.70 * t_span & df[[TIME]] <= t_rng[1] + 0.80 * t_span)
center_v   <- df[[VOLTAGE]][at_center]
center_v   <- center_v[!is.na(center_v)]
mid_v      <- mean(v_rng)
low_level  <- center_v[center_v < mid_v]
high_level <- center_v[center_v > mid_v]
eye_lo     <- as.numeric(quantile(low_level,  0.995, na.rm = TRUE))
eye_hi     <- as.numeric(quantile(high_level, 0.005, na.rm = TRUE))
eye_ht_mv  <- max(0L, round((eye_hi - eye_lo) * 1000L))

# Bracket geometry, placed relative to the time window
x_bar <- t_rng[1] + 0.86 * t_span
x_tip <- 0.01 * t_span

p <- ggplot(raster_df, aes(x = x, y = y)) +
    geom_raster(aes(fill = density), interpolate = TRUE) +
    # Eye height bracket: bar + end ticks + measurement label
    annotate("segment", x = x_bar, xend = x_bar, y = eye_lo, yend = eye_hi,
             color = ANNOT, linewidth = 0.6) +
    annotate("segment", x = x_bar - x_tip, xend = x_bar + x_tip, y = eye_lo, yend = eye_lo,
             color = ANNOT, linewidth = 0.5) +
    annotate("segment", x = x_bar - x_tip, xend = x_bar + x_tip, y = eye_hi, yend = eye_hi,
             color = ANNOT, linewidth = 0.5) +
    annotate("text", x = x_bar + 3 * x_tip, y = (eye_lo + eye_hi) / 2,
             label = paste0(eye_ht_mv, " mV"),
             color = ANNOT, size = 2.5, hjust = 0.0, fontface = "bold") +
    scale_fill_gradientn(
        name     = "Trace count",
        transform = "sqrt",
        colours  = SEQ_FIELDS$colours,
        values   = SEQ_FIELDS$values,
        na.value = PAGE_BG,
        guide    = guide_colorbar(barwidth = 0.5, barheight = 8)
    ) +
    scale_x_continuous(breaks = scales::breaks_width(0.5), expand = c(0.04, 0.0)) +
    scale_y_continuous(breaks = scales::breaks_width(0.25), expand = c(0.06, 0.0)) +
    coord_cartesian(clip = "off") +
    labs(x = TIME, y = VOLTAGE, title = "eye-diagram-basic · r · ggplot2 · anyplot.ai") +
    theme_minimal(base_size = 8) +
    theme(
        plot.background   = element_rect(fill = PAGE_BG,     color = PAGE_BG),
        panel.background  = element_rect(fill = PAGE_BG,     color = NA),
        panel.grid.major  = element_line(color = GRID,       linewidth = 0.3),
        panel.grid.minor  = element_blank(),
        panel.border      = element_rect(fill = NA,          color = INK_SOFT, linewidth = 0.4),
        axis.title        = element_text(color = INK,        size = 10),
        axis.text         = element_text(color = INK_SOFT,   size = 8),
        plot.title        = element_text(color = INK,        size = 12, hjust = 0.0),
        legend.background = element_rect(fill = ELEVATED_BG, color = INK_SOFT, linewidth = 0.3),
        legend.text       = element_text(color = INK_SOFT,   size = 8),
        legend.title      = element_text(color = INK,        size = 10),
        legend.position   = "right",
        plot.margin       = margin(12, 20, 12, 12, "pt")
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
