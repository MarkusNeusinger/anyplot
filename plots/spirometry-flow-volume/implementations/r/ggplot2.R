#' anyplot.ai
#' spirometry-flow-volume: Spirometry Flow-Volume Loop
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-06-17

library(ggplot2)
library(dplyr)
library(ragg)

# --- Theme tokens -----------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"
GRID        <- alpha(INK, 0.15)  # INK at 15 %, the style guide's grid tone

BRAND <- "#009E73"  # Imprint palette position 1 — measured loop (first series)
MUTED <- INK_MUTED  # Imprint semantic anchor "muted" — predicted normal reference

# Constants
FEV1_MEASURED <- 3.55  # L, forced expiratory volume in the first second (loop has no time axis)

# Columns: set these to your table's column names
VOLUME         <- "volume"                      # role: volume
FLOW_EXP       <- "flow_expiratory"             # role: flow_expiratory
FLOW_INSP      <- "flow_inspiratory"            # role: flow_inspiratory
VOLUME_PRED    <- "volume_predicted"            # role: volume_predicted
FLOW_PRED_EXP  <- "flow_predicted_expiratory"   # role: flow_predicted_expiratory
FLOW_PRED_INSP <- "flow_predicted_inspiratory"  # role: flow_predicted_inspiratory

# Data
set.seed(42)
# Forced spirometry maneuver: airflow (L/s) vs lung volume (L). Each row is a
# point on one limb: the expiratory limb rises sharply to Peak Expiratory Flow
# (PEF) and declines roughly linearly; the inspiratory limb is a symmetric U
# below the zero-flow line, drawn back from FVC to 0.
loop_limbs <- function(fvc, pef, pif, v_peak) {
    v_rise <- seq(0, v_peak, length.out = 50)
    v_fall <- seq(v_peak, fvc, length.out = 150)[-1]
    v_exp  <- c(v_rise, v_fall)
    f_exp  <- c(
        pef * (v_rise / v_peak)^0.55,
        pef * (1 - (v_fall - v_peak) / (fvc - v_peak))^1.15
    )
    v_insp <- seq(fvc, 0, length.out = 200)
    f_insp <- -pif * sin(pi * v_insp / fvc)^0.9
    list(
        volume = c(v_exp, v_insp),
        exp    = c(f_exp, rep(NA_real_, length(v_insp))),
        insp   = c(rep(NA_real_, length(v_exp)), f_insp)
    )
}

measured  <- loop_limbs(fvc = 4.6, pef = 9.1, pif = 5.2, v_peak = 0.65)
predicted <- loop_limbs(fvc = 5.1, pef = 10.4, pif = 6.0, v_peak = 0.55)

df <- tibble::tibble(
    !!VOLUME         := measured$volume,
    !!FLOW_EXP       := measured$exp,
    !!FLOW_INSP      := measured$insp,
    !!VOLUME_PRED    := predicted$volume,
    !!FLOW_PRED_EXP  := predicted$exp,
    !!FLOW_PRED_INSP := predicted$insp
)

# Plot
# One closed path per loop: expiratory rows first, then the inspiratory rows.
loop_df <- bind_rows(
    tibble::tibble(
        series = "Measured",
        x = df[[VOLUME]], y = dplyr::coalesce(df[[FLOW_EXP]], df[[FLOW_INSP]])
    ),
    tibble::tibble(
        series = "Predicted normal",
        x = df[[VOLUME_PRED]], y = dplyr::coalesce(df[[FLOW_PRED_EXP]], df[[FLOW_PRED_INSP]])
    )
) %>%
    mutate(series = factor(series, levels = c("Measured", "Predicted normal")))

# Peak Expiratory Flow marker (highest flow on the measured loop) and card values.
pef_idx <- which.max(df[[FLOW_EXP]])
pef_x   <- df[[VOLUME]][pef_idx]
pef_y   <- df[[FLOW_EXP]][pef_idx]
fvc_x   <- max(df[[VOLUME]])
clinical <- paste(
    sprintf("FVC  = %.2f L", fvc_x),
    sprintf("FEV1 = %.2f L", FEV1_MEASURED),
    sprintf("PEF  = %.2f L/s", pef_y),
    sep = "\n"
)

p <- ggplot(loop_df, aes(x, y, color = series, linetype = series)) +
    geom_hline(yintercept = 0, color = INK_SOFT, linewidth = 0.4) +
    geom_path(linewidth = 1.3, lineend = "round") +
    annotate("point", x = pef_x, y = pef_y, color = BRAND, size = 3.6) +
    annotate(
        "text", x = pef_x + 0.2, y = pef_y - 1.3,
        label = "PEF", hjust = 0, vjust = 1,
        color = INK, size = 4.2, fontface = "bold"
    ) +
    annotate(
        "label", x = fvc_x * 0.78, y = pef_y * 1.09, label = clinical,
        hjust = 1, vjust = 1, color = INK, fill = ELEVATED_BG,
        linewidth = 0.3, border.colour = INK_SOFT,
        size = 4.0, lineheight = 1.25, family = "mono"
    ) +
    scale_color_manual(values = c("Measured" = BRAND, "Predicted normal" = MUTED)) +
    scale_linetype_manual(values = c("Measured" = "solid", "Predicted normal" = "dashed")) +
    scale_x_continuous(expand = expansion(mult = 0.02)) +
    labs(
        title = "spirometry-flow-volume · r · ggplot2 · anyplot.ai",
        x = "Volume (L)", y = "Flow (L/s)",
        color = NULL, linetype = NULL
    ) +
    theme_minimal(base_size = 8) +
    theme(
        plot.background  = element_rect(fill = PAGE_BG, color = PAGE_BG),
        panel.background = element_rect(fill = PAGE_BG, color = NA),
        panel.grid.major = element_line(color = GRID, linewidth = 0.25),
        panel.grid.minor = element_blank(),
        axis.title       = element_text(color = INK, size = 11),
        axis.title.x     = element_text(margin = margin(t = 8)),
        axis.title.y     = element_text(margin = margin(r = 8)),
        axis.text        = element_text(color = INK_SOFT, size = 9),
        axis.line        = element_line(color = INK_SOFT, linewidth = 0.4),
        plot.title       = element_text(color = INK, size = 12, margin = margin(b = 12)),
        plot.margin      = margin(18, 22, 14, 16),
        legend.position  = "inside",
        legend.position.inside = c(0.99, 0.99),
        legend.justification = c(1, 1),
        legend.background = element_rect(fill = ELEVATED_BG, color = INK_SOFT, linewidth = 0.3),
        legend.margin    = margin(6, 10, 6, 10),
        legend.text      = element_text(color = INK_SOFT, size = 10),
        legend.key       = element_blank()
    )

# --- Save -------------------------------------------------------------------
ggsave(
    filename = sprintf("plot-%s.png", THEME),
    plot     = p,
    device   = ragg::agg_png,
    width    = 8,
    height   = 4.5,
    units    = "in",
    dpi      = 400
)
