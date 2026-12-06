#' anyplot.ai
#' sn-curve-basic: S-N Curve (Wöhler Curve)
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-11-26

library(ggplot2)
library(dplyr)
library(scales)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"
GRID        <- adjustcolor(INK_SOFT, alpha.f = 0.25)
# Imprint palette
IMPRINT <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
             "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
STRESS <- "Stress Amplitude (MPa)"  # role: stress
CYCLES <- "Cycles to Failure"       # role: cycles

# AISI 1045 steel material properties (MPa)
sigma_u <- 750   # Ultimate tensile strength
sigma_y <- 530   # Yield strength
sigma_e <- 375   # Endurance limit (~50% of UTS, engineering standard for steel)

# Basquin equation: log10(N) = C0 - k * log10(stress)
# C0 chosen so sigma_e maps to N ~ 10^6 (conventional steel endurance life)
k  <- 10
C0 <- 31.74

# Data: replace this block with your own table, for example df <- read.csv("fatigue.csv", check.names = FALSE)
set.seed(42)
stress_levels <- c(620, 580, 540, 500, 460, 430, 410, 390)
reps          <- c(2, 3, 2, 3, 2, 3, 2, 3)
stress        <- rep(stress_levels, reps)
df <- tibble::tibble(
    !!STRESS := stress,
    !!CYCLES := 10^(C0 - k * log10(stress) + rnorm(length(stress), 0, 0.12))
)

# Plot: reads only df and the constants above
# N at endurance limit - left boundary of the infinite-life zone
N_endurance <- 10^(C0 - k * log10(sigma_e))
x_lo <- 10^floor(log10(min(df[[CYCLES]], na.rm = TRUE)))
x_hi <- 10^ceiling(log10(N_endurance * 100))
y_lo <- sigma_e * 0.83
y_hi <- sigma_u * 1.2

# Basquin fit line, log-spaced in the cycle direction for accurate log-scale rendering
fit_df <- tibble::tibble(
    !!CYCLES := 10^seq(log10(x_lo), log10(N_endurance * 0.998), length.out = 300)
) |> mutate(!!STRESS := 10^((C0 - log10(.data[[CYCLES]])) / k))

p <- ggplot() +
    # Infinite-life zone: stronger fill to emphasize key engineering insight
    annotate("rect",
        xmin = N_endurance, xmax = x_hi,
        ymin = y_lo, ymax = sigma_e,
        fill = IMPRINT[4], alpha = 0.14
    ) +
    # Reference lines for key material properties
    geom_hline(yintercept = sigma_u, linetype = "dashed",
               color = IMPRINT[2], linewidth = 0.65, alpha = 0.85) +
    geom_hline(yintercept = sigma_y, linetype = "dashed",
               color = IMPRINT[3], linewidth = 0.65, alpha = 0.85) +
    # Endurance limit thicker — the key design threshold for infinite life
    geom_hline(yintercept = sigma_e, linetype = "longdash",
               color = IMPRINT[4], linewidth = 1.1, alpha = 0.95) +
    # Basquin fit curve
    geom_line(data = fit_df, aes(x = .data[[CYCLES]], y = .data[[STRESS]]),
              color = INK_MUTED, linewidth = 1.0) +
    # Test data scatter (multiple replicates per stress level)
    geom_point(data = df, aes(x = .data[[CYCLES]], y = .data[[STRESS]]),
               shape = 21, size = 3.0, stroke = 0.5,
               color = IMPRINT[1], fill = IMPRINT[1], alpha = 0.85) +
    # Reference line labels — right-aligned near the right edge, clear of the data
    annotate("text", x = x_hi * 10^-0.1, y = sigma_u * 1.05,
             label = "Ultimate Strength (750 MPa)",
             color = IMPRINT[2], hjust = 1, vjust = 0, size = 4.0) +
    annotate("text", x = x_hi * 10^-0.1, y = sigma_y * 1.05,
             label = "Yield Strength (530 MPa)",
             color = IMPRINT[3], hjust = 1, vjust = 0, size = 4.0) +
    annotate("text", x = x_hi * 10^-0.1, y = sigma_e * 1.06,
             label = "Endurance Limit (375 MPa)",
             color = IMPRINT[4], hjust = 1, vjust = 0, size = 4.0,
             fontface = "bold") +
    # Infinite-life region label inside shaded zone
    annotate("text", x = sqrt(N_endurance * x_hi), y = sigma_e * 0.91,
             label = "Infinite Life\nRegion",
             color = INK_MUTED, hjust = 0.5, size = 3.2, fontface = "italic") +
    # Log-log axes
    scale_x_log10(
        limits = c(x_lo, x_hi),
        breaks = 10^(log10(x_lo):log10(x_hi)),
        labels = scales::trans_format("log10", scales::math_format(10^.x))
    ) +
    scale_y_log10(
        limits = c(y_lo, y_hi),
        breaks = c(350, 400, 500, 600, 700, 800),
        labels = scales::comma_format(accuracy = 1)
    ) +
    labs(
        title   = "sn-curve-basic · r · ggplot2 · anyplot.ai",
        x       = CYCLES,
        y       = STRESS,
        caption = "Basquin model: log N = 31.7 − 10 · log σ  |  AISI 1045 steel"
    ) +
    theme_minimal(base_size = 8) +
    theme(
        plot.background  = element_rect(fill = PAGE_BG, color = PAGE_BG),
        panel.background = element_rect(fill = PAGE_BG, color = NA),
        panel.grid.major.x = element_blank(),
        panel.grid.major.y = element_line(color = GRID, linewidth = 0.3),
        panel.grid.minor = element_blank(),
        panel.border     = element_blank(),
        axis.line        = element_line(color = INK_SOFT, linewidth = 0.5),
        axis.ticks       = element_blank(),
        axis.title       = element_text(color = INK, size = 10),
        axis.text        = element_text(color = INK_SOFT, size = 8),
        plot.title       = element_text(color = INK, size = 12, face = "bold"),
        plot.caption     = element_text(color = INK_MUTED, size = 7, hjust = 1),
        plot.margin      = margin(10, 20, 10, 10, "pt")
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
