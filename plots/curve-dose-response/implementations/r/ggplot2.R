#' anyplot.ai
#' curve-dose-response: Pharmacological Dose-Response Curve
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2027-01-02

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
conc_obs_nM <- 10^seq(-1, 5, length.out = 10)
resp_a_true <- 4 + (94 - 4) / (1 + (20  / conc_obs_nM)^1.8)
resp_b_true <- 6 + (88 - 6) / (1 + (800 / conc_obs_nM)^1.1)
df <- tibble::tibble(
    !!CONC     := rep(conc_obs_nM, 2),
    !!RESPONSE := c(
        pmax(0, pmin(100, resp_a_true + rnorm(10, 0, 4))),
        pmax(0, pmin(100, resp_b_true + rnorm(10, 0, 4)))
    ),
    !!SEM      := c(runif(10, 1.5, 3.5), runif(10, 1.5, 3.5)),
    !!COMPOUND := rep(c("Compound 114", "Compound 208"), each = 10)
)

# Plot: reads only df and the constants above
df <- df |> mutate(!!COMPOUND := factor(.data[[COMPOUND]], levels = unique(.data[[COMPOUND]])))
compounds <- levels(df[[COMPOUND]])
comp_colors <- setNames(IMPRINT_PALETTE[seq_along(compounds)], compounds)
CI_LABEL <- paste0("95% CI (", compounds[1], ")")

# Fit a four-parameter logistic per compound by nonlinear least squares
fits <- lapply(compounds, function(g) {
    keep <- df[[COMPOUND]] == g & complete.cases(df[[CONC]], df[[RESPONSE]])
    d <- data.frame(conc = df[[CONC]][keep], resp = df[[RESPONSE]][keep])
    nls(
        resp ~ Bottom + (Top - Bottom) / (1 + (EC50 / conc)^Hill),
        data      = d,
        algorithm = "port",
        start = list(
            Bottom = mean(sort(d$resp)[1:2]), Top = mean(sort(d$resp, decreasing = TRUE)[1:2]),
            EC50 = d$conc[which.min(abs(d$resp - mean(range(d$resp))))], Hill = 1
        ),
        lower = c(-Inf, -Inf, min(d$conc) / 100, 0.1),
        upper = c(Inf, Inf, max(d$conc) * 100, 10),
        control = nls.control(maxiter = 100, warnOnly = TRUE)
    )
})
names(fits) <- compounds

conc_fine <- 10^seq(log10(min(df[[CONC]], na.rm = TRUE)) - 0.5, log10(max(df[[CONC]], na.rm = TRUE)) + 0.5, length.out = 400)
x_left  <- min(conc_fine)
x_right <- max(conc_fine)

curves <- bind_rows(lapply(compounds, function(g) {
    tibble::tibble(
        !!CONC     := conc_fine,
        !!RESPONSE := predict(fits[[g]], newdata = data.frame(conc = conc_fine)),
        !!COMPOUND := factor(g, levels = compounds)
    )
}))

# 95% confidence band for the first compound via the delta method
cf <- coef(fits[[1]])
se_fit <- sapply(conc_fine, function(x) {
    r <- (cf["EC50"] / x)^cf["Hill"]
    denom <- 1 + r
    g <- c(
        r / denom, 1 / denom,
        -(cf["Top"] - cf["Bottom"]) * cf["Hill"] * r / (cf["EC50"] * denom^2),
        -(cf["Top"] - cf["Bottom"]) * r * log(cf["EC50"] / x) / denom^2
    )
    sqrt(as.numeric(t(g) %*% vcov(fits[[1]]) %*% g))
})
pred_1 <- curves[[RESPONSE]][curves[[COMPOUND]] == compounds[1]]
ci <- tibble::tibble(
    !!CONC := conc_fine,
    lo    = pred_1 - 1.96 * se_fit,
    hi    = pred_1 + 1.96 * se_fit,
    label = CI_LABEL
)

# EC50 (half-maximal response) and plateaus per compound
ec <- tibble::tibble(
    !!COMPOUND := factor(compounds, levels = compounds),
    ec50   = sapply(fits, function(f) coef(f)["EC50"]),
    bottom = sapply(fits, function(f) coef(f)["Bottom"]),
    top    = sapply(fits, function(f) coef(f)["Top"])
) |>
    mutate(half = (bottom + top) / 2, text = sprintf("EC50 = %.0f nM", ec50))
span_1 <- ec$top[1] - ec$bottom[1]

# Asymptote lines: one top and one bottom level per compound
asym <- bind_rows(
    ec |> transmute(!!COMPOUND := .data[[COMPOUND]], level = top),
    ec |> transmute(!!COMPOUND := .data[[COMPOUND]], level = bottom)
)

p <- ggplot() +
    geom_ribbon(
        data = ci,
        aes(x = .data[[CONC]], ymin = .data[["lo"]], ymax = .data[["hi"]], fill = .data[["label"]]),
        alpha = 0.18
    ) +
    # Top and bottom asymptotes of each compound, in its color
    geom_hline(
        data = asym,
        aes(yintercept = .data[["level"]], color = .data[[COMPOUND]]),
        linetype = "dashed", linewidth = 0.4, alpha = 0.7, show.legend = FALSE
    ) +
    # EC50 crosshairs meeting each curve at its half-maximal response
    geom_segment(
        data = ec,
        aes(x = .data[["ec50"]], xend = .data[["ec50"]], y = -Inf, yend = .data[["half"]], color = .data[[COMPOUND]]),
        linetype = "dashed", linewidth = 0.7, show.legend = FALSE
    ) +
    geom_segment(
        data = ec,
        aes(x = x_left, xend = .data[["ec50"]], y = .data[["half"]], yend = .data[["half"]], color = .data[[COMPOUND]]),
        linetype = "dashed", linewidth = 0.7, show.legend = FALSE
    ) +
    geom_line(
        data = curves,
        aes(x = .data[[CONC]], y = .data[[RESPONSE]], color = .data[[COMPOUND]]),
        linewidth = 1.4
    ) +
    geom_errorbar(
        data = df,
        aes(
            x = .data[[CONC]],
            ymin = .data[[RESPONSE]] - .data[[SEM]], ymax = .data[[RESPONSE]] + .data[[SEM]],
            color = .data[[COMPOUND]]
        ),
        width = 0.08, linewidth = 0.7
    ) +
    geom_point(
        data = df,
        aes(x = .data[[CONC]], y = .data[[RESPONSE]], color = .data[[COMPOUND]]),
        size = 2.5, shape = 21, fill = PAGE_BG, stroke = 1.2
    ) +
    # EC50 labels sit below-right of each crossing, clear of the rising curves
    geom_label(
        data = ec,
        aes(x = .data[["ec50"]] * 1.5, y = .data[["half"]] - 0.12 * span_1, label = .data[["text"]], color = .data[[COMPOUND]]),
        fill = ELEVATED_BG, linewidth = 0.15, label.padding = unit(0.12, "lines"),
        size = 3.0, hjust = 0, fontface = "italic", show.legend = FALSE
    ) +
    annotate(
        "text",
        x = ec$ec50[2] * 1.3, y = ec$bottom[1] + 0.2 * span_1,
        label = sprintf("EC50 ratio (%s/%s): %.0f×", compounds[2], compounds[1], ec$ec50[2] / ec$ec50[1]),
        color = INK_MUTED, size = 2.5, hjust = 0, fontface = "italic"
    ) +
    scale_x_log10(
        breaks = 10^(-1:5),
        labels = c("0.1", "1", "10", "100", "1k", "10k", "100k"),
        limits = c(x_left, x_right)
    ) +
    scale_y_continuous(breaks = seq(0, 100, 20), limits = c(-5, 108)) +
    scale_color_manual(values = comp_colors) +
    scale_fill_manual(values = setNames(comp_colors[1], CI_LABEL)) +
    guides(color = guide_legend(order = 1), fill = guide_legend(order = 2)) +
    labs(
        title = "curve-dose-response · r · ggplot2 · anyplot.ai",
        x = CONC, y = RESPONSE, color = NULL, fill = NULL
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
        legend.background = element_rect(
            fill = ELEVATED_BG, color = INK_MUTED, linewidth = 0.25
        ),
        legend.text       = element_text(color = INK_SOFT, size = 8),
        legend.key.size        = unit(1.2, "lines"),
        legend.position        = "inside",
        legend.position.inside = c(0.14, 0.78),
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
