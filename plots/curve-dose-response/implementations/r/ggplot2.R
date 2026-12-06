#' anyplot.ai
#' curve-dose-response: Pharmacological Dose-Response Curve
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-06-24

library(ggplot2)
library(dplyr)
library(tibble)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"
GRID        <- alpha(INK, 0.15)

# Imprint palette
IMPRINT_PALETTE <- c(
    "#009E73", "#C475FD", "#4467A3", "#BD8233",
    "#AE3030", "#2ABCCD", "#954477", "#99B314"
)

# Columns: set these to your table's column names
CONC     <- "Concentration (nM)"  # role: concentration
RESPONSE <- "Response (%)"        # role: response
COMPOUND <- "Compound"            # role: compound
SEM      <- "SEM (%)"             # role: response_sem

# Data: replace this block with your own table, for example df <- read.csv("assay.csv", check.names = FALSE)
set.seed(42)
conc_nM     <- 10^seq(-1, 5, length.out = 10)
resp_a_true <- 4 + (94 - 4) / (1 + (20  / conc_nM)^1.8)
resp_b_true <- 6 + (88 - 6) / (1 + (800 / conc_nM)^1.1)

df <- tibble(
    !!CONC     := rep(conc_nM, 2),
    !!RESPONSE := c(
        pmax(0, pmin(100, resp_a_true + rnorm(10, 0, 4))),
        pmax(0, pmin(100, resp_b_true + rnorm(10, 0, 4)))
    ),
    !!SEM      := c(runif(10, 1.5, 3.5), runif(10, 1.5, 3.5)),
    !!COMPOUND  := rep(c("Compound A", "Compound B"), each = 10)
)

# Plot: reads only df and the constants above
compounds <- unique(df[[COMPOUND]])
comp_colors <- setNames(IMPRINT_PALETTE[seq_along(compounds)], compounds)

# Concentration range of the curves: half a decade beyond the data on each side
log_lo <- log10(min(df[[CONC]], na.rm = TRUE))
log_hi <- log10(max(df[[CONC]], na.rm = TRUE))
x_left  <- 10^(log_lo - 0.5)
x_right <- 10^(log_hi + 0.5)
conc_fine <- 10^seq(log10(x_left), log10(x_right), length.out = 400)

# Fit a 4PL model per compound by nonlinear least squares
fits <- lapply(compounds, function(cmp) {
    d <- na.omit(data.frame(
        conc     = df[[CONC]][df[[COMPOUND]] == cmp],
        response = df[[RESPONSE]][df[[COMPOUND]] == cmp]
    ))
    d <- d[d$conc > 0, ]
    r_lo <- min(d$response)
    r_hi <- max(d$response)
    pad  <- 0.5 * (r_hi - r_lo)
    mid  <- (r_lo + r_hi) / 2
    # Bounded port fit keeps the optimiser inside the 4PL's valid region
    nls(
        response ~ Bottom + (Top - Bottom) / (1 + (EC50 / conc)^Hill),
        data      = d,
        start     = list(
            Bottom = r_lo, Top = r_hi,
            EC50   = d$conc[which.min(abs(d$response - mid))], Hill = 1.5
        ),
        algorithm = "port",
        control   = nls.control(maxiter = 200, warnOnly = TRUE),
        lower     = c(r_lo - pad, r_lo, min(d$conc) / 10, 0.2),
        upper     = c(r_hi, r_hi + pad, max(d$conc) * 10, 8)
    )
})
names(fits) <- compounds

df_curves <- bind_rows(lapply(compounds, function(cmp) {
    tibble(
        !!CONC     := conc_fine,
        !!RESPONSE := predict(fits[[cmp]], newdata = data.frame(conc = conc_fine)),
        !!COMPOUND := cmp
    )
}))

# Per-compound parameters for the EC50 crosshairs and labels
info <- bind_rows(lapply(seq_along(compounds), function(i) {
    cf <- coef(fits[[i]])
    tibble(
        !!COMPOUND := compounds[i],
        ec50   = unname(cf["EC50"]),
        mid    = unname((cf["Bottom"] + cf["Top"]) / 2),
        bottom = unname(cf["Bottom"]),
        top    = unname(cf["Top"]),
        lab_dy = c(-10, 8)[(i - 1) %% 2 + 1],
        lab_dx = c(2.0, 1.8)[(i - 1) %% 2 + 1]
    )
}))

# 95% confidence band for the first compound via the delta method
# (gradient of the 4PL with respect to its parameters)
coef_1 <- coef(fits[[1]])
vcov_1 <- vcov(fits[[1]])
pred_1 <- predict(fits[[1]], newdata = data.frame(conc = conc_fine))
se_1 <- sapply(conc_fine, function(x) {
    r <- (coef_1["EC50"] / x)^coef_1["Hill"]
    denom <- 1 + r
    span <- coef_1["Top"] - coef_1["Bottom"]
    g <- c(r / denom, 1 / denom,
           -span * coef_1["Hill"] * r / (coef_1["EC50"] * denom^2),
           -span * r * log(coef_1["EC50"] / x) / denom^2)
    sqrt(as.numeric(t(g) %*% vcov_1 %*% g))
})
df_ci <- tibble(conc = conc_fine, ymin = pred_1 - 1.96 * se_1, ymax = pred_1 + 1.96 * se_1)

# Response axis: a little beyond the lowest bar and the highest asymptote
y_lo <- min(df[[RESPONSE]] - df[[SEM]], info$bottom, na.rm = TRUE) - 9
y_hi <- max(df[[RESPONSE]] + df[[SEM]], info$top, na.rm = TRUE) + 8

# Potency ratio between the first two compounds, when there are two
short_name <- function(x) sub(".* ", "", x)
ratio_layer <- if (nrow(info) >= 2) {
    annotate(
        "text",
        x = 10^(log_hi - 1), y = info$bottom[1] + 0.25 * (info$top[1] - info$bottom[1]),
        label = sprintf(
            "Potency ratio (%s/%s): %.0f×",
            short_name(info[[COMPOUND]][2]), short_name(info[[COMPOUND]][1]),
            info$ec50[2] / info$ec50[1]
        ),
        color = INK_MUTED, size = 2.8, hjust = 0.5, fontface = "italic"
    )
}

p <- ggplot() +
    # 95% CI ribbon: first compound only
    geom_ribbon(
        data  = df_ci,
        aes(x = conc, ymin = ymin, ymax = ymax),
        fill  = IMPRINT_PALETTE[1],
        alpha = 0.18
    ) +
    # Top and bottom asymptote dashed lines (first compound)
    geom_hline(
        yintercept = c(info$top[1], info$bottom[1]),
        linetype = "dashed", color = INK_SOFT, linewidth = 0.4
    ) +
    # Asymptote labels at right margin
    annotate(
        "text",
        x = x_right * 0.88, y = c(info$top[1], info$bottom[1]) + 3.5,
        label = c("Top", "Bottom"), color = INK_MUTED, size = 2.6, hjust = 1, fontface = "italic"
    ) +
    # EC50 crosshairs: vertical down to the axis, horizontal out to the left edge
    geom_segment(
        data = info,
        aes(x = ec50, xend = ec50, y = y_lo + 2, yend = mid, color = .data[[COMPOUND]]),
        linetype = "dashed", linewidth = 0.7
    ) +
    geom_segment(
        data = info,
        aes(x = x_left, xend = ec50, y = mid, yend = mid, color = .data[[COMPOUND]]),
        linetype = "dashed", linewidth = 0.7
    ) +
    # Fitted 4PL curves
    geom_line(
        data      = df_curves,
        aes(x = .data[[CONC]], y = .data[[RESPONSE]], color = .data[[COMPOUND]]),
        linewidth = 1.4
    ) +
    # Observed data: error bars then points (bars behind points)
    geom_errorbar(
        data      = df,
        aes(x = .data[[CONC]], ymin = .data[[RESPONSE]] - .data[[SEM]],
            ymax = .data[[RESPONSE]] + .data[[SEM]], color = .data[[COMPOUND]]),
        width     = 0.08,
        linewidth = 0.7
    ) +
    geom_point(
        data   = df,
        aes(x = .data[[CONC]], y = .data[[RESPONSE]], color = .data[[COMPOUND]]),
        size   = 2.5,
        shape  = 21,
        fill   = PAGE_BG,
        stroke = 1.2
    ) +
    # EC50 value labels with a background box
    geom_label(
        data = info,
        aes(x = ec50 * lab_dx, y = mid + lab_dy, label = sprintf("EC50 = %.0f nM", ec50),
            color = .data[[COMPOUND]]),
        fill          = ELEVATED_BG,
        linewidth     = 0.15,
        label.padding = unit(0.12, "lines"),
        size = 3.0, hjust = 0, fontface = "italic",
        show.legend = FALSE
    ) +
    ratio_layer +
    scale_x_log10(
        breaks = 10^seq(ceiling(log_lo), floor(log_hi) + 1),
        labels = \(b) ifelse(b >= 1000, paste0(b / 1000, "k"), as.character(b)),
        limits = c(x_left, x_right)
    ) +
    scale_y_continuous(breaks = seq(0, 100, 20), limits = c(y_lo, y_hi)) +
    scale_color_manual(values = comp_colors, name = NULL) +
    labs(
        x = CONC, y = RESPONSE,
        title = "curve-dose-response · r · ggplot2 · anyplot.ai"
    ) +
    theme_minimal(base_size = 8) +
    theme(
        plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
        panel.background  = element_rect(fill = PAGE_BG, color = NA),
        panel.grid.major  = element_line(color = GRID, linewidth = 0.3),
        panel.grid.minor  = element_blank(),
        panel.border      = element_blank(),
        axis.line.x       = element_line(color = INK_SOFT, linewidth = 0.4),
        axis.line.y       = element_line(color = INK_SOFT, linewidth = 0.4),
        axis.ticks        = element_line(color = INK_SOFT, linewidth = 0.3),
        axis.title        = element_text(color = INK,      size = 10),
        axis.text         = element_text(color = INK_SOFT, size = 8),
        plot.title        = element_text(
            color = INK, size = 12, hjust = 0.5,
            margin = margin(b = 8)
        ),
        legend.background = element_rect(fill = ELEVATED_BG, color = NA),
        legend.text       = element_text(color = INK_SOFT, size = 8),
        legend.key.size        = unit(1.2, "lines"),
        legend.position        = "inside",
        legend.position.inside = c(0.13, 0.78),
        plot.margin            = margin(t = 10, r = 15, b = 10, l = 10)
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
