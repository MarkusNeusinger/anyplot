#' anyplot.ai
#' ecg-twelve-lead: ECG/EKG 12-Lead Waveform Display
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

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
CAL_W_MM  <- 5       # calibration pulse width, mm (0.2 s at 25 mm/s)
# Normal intervals (s): PR = P onset to QRS onset, QRS = QRS duration, QT = QRS onset to T end
PR_S      <- 0.18
QRS_S     <- 0.10
QT_S      <- 0.36
QRS_ON    <- -0.04   # QRS onset relative to the R peak, s
LABEL_DY  <- 19.5    # lead label centre above its baseline, mm (keeps it clear of the tallest R wave)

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
RR <- 60 / 72                                   # ~72 bpm normal sinus rhythm
time_s <- seq(0, by = 0.001, length.out = 2500) # 2.5 s per strip at 1000 Hz (exactly 3 beats)
phase <- ((time_s - 0.30 + RR / 2) %% RR) - RR / 2

# Wave shapes (Gaussians, half-width 2.2 sd) placed so that the intervals hold:
# P onset to QRS onset = PR, Q onset to S end = QRS, QRS onset to T end = QT.
# No noise: the baseline between beats is flat.
bump <- function(centre, sd) exp(-0.5 * ((phase - centre) / sd)^2)
shape <- cbind(
    p  = bump(QRS_ON - PR_S + 2.2 * 0.020, 0.020),
    q  = bump(QRS_ON + 2.2 * 0.006, 0.006),
    r  = bump(0, 0.009),
    s  = bump(QRS_ON + QRS_S - 2.2 * 0.009, 0.009),
    tw = bump(QRS_ON + QT_S - 2.2 * 0.040, 0.040)
)

# Wave amplitudes (mV) per lead. Only I and II are free; the other limb leads
# follow from them at every sample (Einthoven / Goldberger): III = II - I,
# aVR = -(I + II) / 2, aVL = I - II / 2, aVF = II - I / 2.
amp_i  <- c(p = 0.15, q = -0.04, r = 0.85, s = -0.10, tw = 0.22)
amp_ii <- c(p = 0.20, q = -0.04, r = 1.20, s = -0.10, tw = 0.32)
limb <- rbind(amp_i, amp_ii, amp_ii - amp_i, -(amp_i + amp_ii) / 2,
              amp_i - amp_ii / 2, amp_ii - amp_i / 2)
rownames(limb) <- c(LEAD_I, LEAD_II, LEAD_III, LEAD_AVR, LEAD_AVL, LEAD_AVF)

# Precordial leads: rS pattern in V1-V2, R growing to V4-V6
chest <- rbind(
    c(p = 0.08, q =  0.00, r = 0.30, s = -0.85, tw = -0.12),
    c(p = 0.10, q =  0.00, r = 0.45, s = -1.25, tw =  0.24),
    c(p = 0.12, q = -0.05, r = 0.85, s = -0.85, tw =  0.30),
    c(p = 0.12, q = -0.08, r = 1.45, s = -0.30, tw =  0.38),
    c(p = 0.12, q = -0.10, r = 1.35, s = -0.22, tw =  0.36),
    c(p = 0.10, q = -0.08, r = 1.15, s = -0.16, tw =  0.32)
)
rownames(chest) <- LEAD_V

amps <- rbind(limb, chest)
df <- tibble::as_tibble(c(setNames(list(time_s), TIME), as.data.frame(shape %*% t(amps))))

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
        x = c(-10, -9, -9, -9 + CAL_W_MM, -9 + CAL_W_MM, -2),
        y = c(row_y, rhythm_y)[i] + c(0, 0, cal_h, cal_h, 0, 0),
        grp = i
    )
}))

# Lead name labels at the top-left of each strip, plus the rhythm strip's Lead II
labels <- bind_rows(lapply(seq_along(LAYOUT), function(r) {
    tibble::tibble(x = col_x(seq_along(LAYOUT[[r]])) + 2, y = row_y[r] + LABEL_DY,
                   lead = lead_label(LAYOUT[[r]]))
}))
labels <- bind_rows(labels, tibble::tibble(x = 2, y = rhythm_y + LABEL_DY, lead = lead_label(LEAD_II)))

# Grid spanning the full display: 1 mm minor, 5 mm major
x_lo <- -11
x_hi <- n_col * cell_mm + 1
y_lo <- -3
y_hi <- max(row_y) + 25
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
