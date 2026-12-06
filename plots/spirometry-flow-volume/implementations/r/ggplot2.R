#' anyplot.ai
#' spirometry-flow-volume: Spirometry Flow-Volume Loop
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-06-17

library(ggplot2)
library(dplyr)
library(tidyr)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"
GRID        <- alpha(INK, 0.15)

# Imprint palette: position 1 is the measured loop, the muted anchor the reference
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")
MUTED <- INK_MUTED

# Constants
FEV1_L <- 3.55  # FEV1 of the measured maneuver; the loop has no time axis to derive it from

# Columns: set these to your table's column names
VOLUME           <- "Volume (L)"                          # role: volume
FLOW_EXP         <- "Expiratory flow (L/s)"               # role: flow_expiratory
FLOW_INSP        <- "Inspiratory flow (L/s)"              # role: flow_inspiratory
VOLUME_PRED      <- "Predicted volume (L)"                # role: volume_predicted
FLOW_PRED_EXP    <- "Predicted expiratory flow (L/s)"     # role: flow_predicted_expiratory
FLOW_PRED_INSP   <- "Predicted inspiratory flow (L/s)"    # role: flow_predicted_inspiratory
FLOW_AXIS        <- "Flow (L/s)"
MEASURED_LABEL   <- "Measured"
PREDICTED_LABEL  <- "Predicted normal"

# Data: replace this block with your own table, for example df <- read.csv("spirometry.csv", check.names = FALSE)
# One row per point along the loop, in order: the expiratory limb (flow above zero)
# comes first, then the inspiratory limb (flow below zero); the other limb's column is NA.
set.seed(42)
flow_volume_loop <- function(fvc, pef, pif, v_peak) {
    # Expiratory limb: 0 -> FVC, sharp rise to PEF then near-linear decline.
    v_rise <- seq(0, v_peak, length.out = 50)
    f_rise <- pef * (v_rise / v_peak)^0.55
    v_fall <- seq(v_peak, fvc, length.out = 150)[-1]
    f_fall <- pef * (1 - (v_fall - v_peak) / (fvc - v_peak))^1.15
    # Inspiratory limb: FVC -> 0, symmetric U-shaped curve (negative flow).
    v_insp <- seq(fvc, 0, length.out = 200)
    f_insp <- -pif * sin(pi * v_insp / fvc)^0.9
    list(
        volume = c(v_rise, v_fall, v_insp),
        exp    = c(f_rise, f_fall, rep(NA_real_, length(v_insp))),
        insp   = c(rep(NA_real_, length(v_rise) + length(v_fall)), f_insp)
    )
}
measured  <- flow_volume_loop(fvc = 4.6, pef = 9.1,  pif = 5.2, v_peak = 0.65)
predicted <- flow_volume_loop(fvc = 5.1, pef = 10.4, pif = 6.0, v_peak = 0.55)
df <- tibble::tibble(
    !!VOLUME         := measured$volume,
    !!FLOW_EXP       := measured$exp,
    !!FLOW_INSP      := measured$insp,
    !!VOLUME_PRED    := predicted$volume,
    !!FLOW_PRED_EXP  := predicted$exp,
    !!FLOW_PRED_INSP := predicted$insp
)

# Plot: reads only df and the constants above
# Stack the two loops into one long table; the flow of a row is its expiratory or its inspiratory value.
loop_df <- bind_rows(
    tibble::tibble(
        series = MEASURED_LABEL,
        volume = df[[VOLUME]],
        flow   = coalesce(df[[FLOW_EXP]], df[[FLOW_INSP]])
    ),
    tibble::tibble(
        series = PREDICTED_LABEL,
        volume = df[[VOLUME_PRED]],
        flow   = coalesce(df[[FLOW_PRED_EXP]], df[[FLOW_PRED_INSP]])
    )
) %>%
    mutate(series = factor(series, levels = c(MEASURED_LABEL, PREDICTED_LABEL)))

# PEF marker: highest expiratory flow of the measured loop.
pef_row <- which.max(df[[FLOW_EXP]])
pef_x   <- df[[VOLUME]][pef_row]
pef_y   <- df[[FLOW_EXP]][pef_row]
fvc     <- max(df[[VOLUME]], na.rm = TRUE)
flow_top <- max(loop_df$flow, na.rm = TRUE)

clinical <- paste(
    sprintf("FVC  = %.2f L", fvc),
    sprintf("FEV1 = %.2f L", FEV1_L),
    sprintf("PEF  = %.2f L/s", pef_y),
    sep = "\n"
)

p <- ggplot(loop_df, aes(x = volume, y = flow, color = series, linetype = series)) +
    geom_hline(yintercept = 0, color = INK_SOFT, linewidth = 0.4) +
    geom_path(linewidth = 1.3, lineend = "round") +
    annotate("point", x = pef_x, y = pef_y, color = IMPRINT_PALETTE[1], size = 3.6) +
    annotate(
        "text", x = pef_x + 0.2, y = pef_y - 1.4,
        label = "PEF", hjust = 0, vjust = 0.5,
        color = INK, size = 4.2, fontface = "bold"
    ) +
    annotate(
        "label", x = fvc * 0.99, y = flow_top * 0.69, label = clinical,
        hjust = 1, vjust = 1, color = INK, fill = ELEVATED_BG,
        linewidth = 0.3, border.colour = INK_SOFT, size = 3.6, lineheight = 1.25, family = "mono",
        label.padding = unit(0.45, "lines")
    ) +
    scale_color_manual(values = setNames(c(IMPRINT_PALETTE[1], MUTED), c(MEASURED_LABEL, PREDICTED_LABEL))) +
    scale_linetype_manual(values = setNames(c("solid", "dashed"), c(MEASURED_LABEL, PREDICTED_LABEL))) +
    scale_x_continuous(expand = expansion(mult = 0.02)) +
    labs(
        title = "spirometry-flow-volume · r · ggplot2 · anyplot.ai",
        x = VOLUME, y = FLOW_AXIS,
        color = NULL, linetype = NULL
    ) +
    theme_minimal(base_size = 8) +
    theme(
        plot.background  = element_rect(fill = PAGE_BG, color = PAGE_BG),
        panel.background = element_rect(fill = PAGE_BG, color = NA),
        panel.grid.major = element_line(color = GRID, linewidth = 0.3),
        panel.grid.minor = element_blank(),
        axis.title       = element_text(color = INK, size = 10),
        axis.title.x     = element_text(margin = margin(t = 8)),
        axis.title.y     = element_text(margin = margin(r = 8)),
        axis.text        = element_text(color = INK_SOFT, size = 8),
        axis.line        = element_line(color = INK_SOFT, linewidth = 0.4),
        plot.title       = element_text(color = INK, size = 12, margin = margin(b = 12)),
        plot.margin      = margin(18, 22, 14, 16),
        legend.position  = "inside",
        legend.position.inside = c(0.99, 0.99),
        legend.justification = c(1, 1),
        legend.background = element_rect(fill = ELEVATED_BG, color = NA),
        legend.margin    = margin(6, 10, 6, 10),
        legend.text      = element_text(color = INK_SOFT, size = 8),
        legend.key.width = unit(1.6, "cm"),
        legend.key       = element_blank()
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
