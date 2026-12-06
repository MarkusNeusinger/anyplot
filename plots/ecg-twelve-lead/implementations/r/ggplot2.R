#' anyplot.ai
#' ecg-twelve-lead: ECG/EKG 12-Lead Waveform Display
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-06-17

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens
THEME    <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG  <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK      <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint palette: the ECG trace is the single data series, so position 1 (#009E73)
BRAND <- "#009E73"

# ECG paper grid uses the classic medical red/pink, derived from the Imprint
# matte-red anchor (#AE3030). Lighter on the dark surface so it stays visible.
GRID_COL    <- if (THEME == "light") "#AE3030" else "#D98C8C"
MINOR_ALPHA <- if (THEME == "light") 0.16 else 0.24
MAJOR_ALPHA <- if (THEME == "light") 0.38 else 0.50

# Constants
# Standard ECG paper scale: 25 mm/s (time) and 10 mm/mV (voltage). Working in
# millimetre coordinates keeps one small grid box (1 mm) = 0.04 s = 0.1 mV.
MM_PER_S  <- 25
MM_PER_MV <- 10
ROW_GAP   <- 42      # mm between clinical rows
CAL_MV    <- 1       # calibration pulse height, mV

# Columns: set these to your table's column names
TIME      <- "time"       # role: time
LEAD_I    <- "lead_I"     # role: lead_I
LEAD_II   <- "lead_II"    # role: lead_II
LEAD_III  <- "lead_III"   # role: lead_III
LEAD_AVR  <- "lead_aVR"   # role: lead_aVR
LEAD_AVL  <- "lead_aVL"   # role: lead_aVL
LEAD_AVF  <- "lead_aVF"   # role: lead_aVF
LEAD_V    <- c("lead_V1", "lead_V2", "lead_V3", "lead_V4", "lead_V5", "lead_V6")  # role: lead_V

# Standard clinical 3x4 layout: one vector per row, left to right
LAYOUT <- list(
    c(LEAD_I, LEAD_AVR, LEAD_V[1], LEAD_V[4]),
    c(LEAD_II, LEAD_AVL, LEAD_V[2], LEAD_V[5]),
    c(LEAD_III, LEAD_AVF, LEAD_V[3], LEAD_V[6])
)

# Data: replace this block with your own table, for example df <- read.csv("ecg.csv", check.names = FALSE)
set.seed(42)
RR <- 60 / 72                                   # ~72 bpm normal sinus rhythm
time_s <- seq(0, 2.5, length.out = 2500)        # 2.5 s per strip at 1000 Hz (exactly 3 beats)
phase <- ((time_s - 0.30 + RR / 2) %% RR) - RR / 2

# Per-lead wave amplitudes (mV) reproduce normal precordial/limb morphology:
# rS pattern in V1-V2, tall R in V4-V6, fully inverted aVR, etc.
amps <- tibble::tribble(
    ~lead,    ~p,    ~q,    ~r,    ~s,    ~tw,
    LEAD_I,    0.10, -0.04,  0.85, -0.10,  0.22,
    LEAD_AVR, -0.10,  0.00, -0.75,  0.00, -0.22,
    LEAD_V[1], 0.08,  0.00,  0.30, -0.85, -0.12,
    LEAD_V[4], 0.12, -0.08,  1.45, -0.30,  0.38,
    LEAD_II,   0.16, -0.04,  1.20, -0.10,  0.32,
    LEAD_AVL,  0.06, -0.03,  0.48, -0.16,  0.13,
    LEAD_V[2], 0.10,  0.00,  0.45, -1.25,  0.24,
    LEAD_V[5], 0.12, -0.10,  1.35, -0.22,  0.36,
    LEAD_III,  0.09,  0.00,  0.62, -0.05,  0.16,
    LEAD_AVF,  0.13, -0.03,  0.88, -0.08,  0.24,
    LEAD_V[3], 0.12, -0.05,  0.85, -0.85,  0.30,
    LEAD_V[6], 0.10, -0.08,  1.15, -0.16,  0.32
)

leads <- lapply(seq_len(nrow(amps)), function(i) {
    a <- amps[i, ]
    a$p * exp(-0.5 * ((phase + 0.190) / 0.022)^2) +
        a$q * exp(-0.5 * ((phase + 0.025) / 0.0085)^2) +
        a$r * exp(-0.5 * ((phase + 0.000) / 0.011)^2) +
        a$s * exp(-0.5 * ((phase - 0.028) / 0.011)^2) +
        a$tw * exp(-0.5 * ((phase - 0.200) / 0.045)^2) +
        rnorm(length(time_s), 0, 0.008)
})
names(leads) <- amps$lead
df <- tibble::as_tibble(c(setNames(list(time_s), TIME), leads))

# Plot: reads only df and the constants above
t_s      <- df[[TIME]] - min(df[[TIME]], na.rm = TRUE)   # seconds from the first sample
cell_s   <- max(t_s, na.rm = TRUE)               # duration of one strip, s
cell_mm  <- cell_s * MM_PER_S                    # width of one strip, mm
n_col    <- max(lengths(LAYOUT))
n_row    <- length(LAYOUT)
# Heart rate read back from the data: R peaks (Lead II crossing 60 % of its maximum) per minute
lead2    <- df[[LEAD_II]]
n_beats  <- sum(diff(lead2 > 0.6 * max(lead2, na.rm = TRUE)) == 1, na.rm = TRUE)
bpm      <- round(n_beats / cell_s * 60)
rhythm_y <- 12                                   # rhythm strip baseline, mm
row_y    <- (rhythm_y - 10) + ROW_GAP * rev(seq_len(n_row))   # strip baselines, top row highest
col_x    <- function(c) (c - 1) * cell_mm

lead_label <- function(v) sub("^lead_", "", v)

# 12 strips, one long table keyed by lead
strips <- bind_rows(lapply(seq_along(LAYOUT), function(r) {
    bind_rows(lapply(seq_along(LAYOUT[[r]]), function(c) {
        v <- LAYOUT[[r]][c]
        tibble::tibble(
            x = col_x(c) + t_s * MM_PER_S,
            y = row_y[r] + (df[[v]] - median(df[[v]], na.rm = TRUE)) * MM_PER_MV,
            lead = v
        )
    }))
}))

# Full-length Lead II rhythm strip: the same 3-beat strip repeated across the width
rhythm <- tibble::tibble(
    x = as.vector(outer(t_s * MM_PER_S, col_x(seq_len(n_col)), "+")),
    y = rhythm_y + rep(df[[LEAD_II]] - median(df[[LEAD_II]], na.rm = TRUE), times = n_col) * MM_PER_MV
)

# 1 mV calibration pulse (rectangular step) in the left margin of every row
cal_h <- CAL_MV * MM_PER_MV
cal <- bind_rows(lapply(seq_along(c(row_y, rhythm_y)), function(i) {
    tibble::tibble(
        x = c(-9, -6, -6, -3, -3, -0.5),
        y = c(row_y, rhythm_y)[i] + c(0, 0, cal_h, cal_h, 0, 0),
        grp = i
    )
}))

# Lead name labels at the top-left of each strip, plus the rhythm strip's Lead II
labels <- bind_rows(lapply(seq_along(LAYOUT), function(r) {
    tibble::tibble(x = col_x(seq_along(LAYOUT[[r]])) + 2, y = row_y[r] + 16,
                   lead = lead_label(LAYOUT[[r]]))
}))
labels <- bind_rows(labels, tibble::tibble(x = 2, y = rhythm_y + 16, lead = lead_label(LEAD_II)))

# Grid spanning the full display: 1 mm minor, 5 mm major
x_lo <- -11
x_hi <- n_col * cell_mm + 1
y_lo <- -3
y_hi <- max(row_y) + 23
minor_x <- seq(-10, n_col * cell_mm, by = 1)
minor_y <- seq(0, y_hi - 1, by = 1)
major_x <- seq(-10, n_col * cell_mm, by = 5)
major_y <- seq(0, y_hi - 1, by = 5)

p <- ggplot() +
    geom_vline(xintercept = minor_x, color = GRID_COL, linewidth = 0.12, alpha = MINOR_ALPHA) +
    geom_hline(yintercept = minor_y, color = GRID_COL, linewidth = 0.12, alpha = MINOR_ALPHA) +
    geom_vline(xintercept = major_x, color = GRID_COL, linewidth = 0.30, alpha = MAJOR_ALPHA) +
    geom_hline(yintercept = major_y, color = GRID_COL, linewidth = 0.30, alpha = MAJOR_ALPHA) +
    geom_path(data = cal, aes(x = x, y = y, group = grp), color = INK, linewidth = 0.5) +
    geom_path(data = strips, aes(x = x, y = y, group = lead), color = BRAND, linewidth = 0.42) +
    geom_path(data = rhythm, aes(x = x, y = y), color = BRAND, linewidth = 0.42) +
    geom_text(
        data = labels, aes(x = x, y = y, label = lead),
        color = INK, fontface = "bold", size = 4, hjust = 0
    ) +
    labs(
        title = "ecg-twelve-lead · r · ggplot2 · anyplot.ai",
        subtitle = sprintf(
            "Synthetic normal sinus rhythm (~%d bpm) · %d mm/s · %d mm/mV · %d mV calibration",
            bpm, MM_PER_S, MM_PER_MV, CAL_MV
        )
    ) +
    coord_fixed(ratio = 1, xlim = c(x_lo, x_hi), ylim = c(y_lo, y_hi), expand = FALSE) +
    theme_void(base_size = 8) +
    theme(
        plot.background = element_rect(fill = PAGE_BG, color = PAGE_BG),
        panel.background = element_rect(fill = PAGE_BG, color = NA),
        plot.title = element_text(color = INK, size = 13, face = "bold", hjust = 0.5,
                                  margin = margin(b = 4)),
        plot.subtitle = element_text(color = INK_SOFT, size = 8.5, hjust = 0.5,
                                     margin = margin(b = 8)),
        plot.margin = margin(14, 18, 14, 18)
    )

# Save
ggsave(
    filename = sprintf("plot-%s.png", THEME),
    plot = p,
    device = ragg::agg_png,
    width = 8,
    height = 4.5,
    units = "in",
    dpi = 400
)
