#' anyplot.ai
#' line-arrhenius: Arrhenius Plot for Reaction Kinetics
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 86/100 | Updated: 2026-12-06

library(ggplot2)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)

# Imprint palette (canonical order, theme-independent)
IMPRINT_PALETTE <- c(
    "#009E73", "#C475FD", "#4467A3", "#BD8233",
    "#AE3030", "#2ABCCD", "#954477", "#99B314"
)

# Constants
R_GAS <- 8.314   # J/(mol K)

# Columns: set these to your table's column names
TEMPERATURE <- "Temperature (K)"            # role: temperature_K
RATE        <- "Rate constant k (1/s)"      # role: rate_constant_k

# Data: replace this block with your own table, for example df <- read.csv("kinetics.csv", check.names = FALSE)
# H2O2 catalytic decomposition, Ea ~ 75 kJ/mol
set.seed(42)
EA_TRUE <- 75000   # J/mol
A_PRE   <- 1e12    # pre-exponential factor (1/s)
temps_K <- c(298, 313, 328, 343, 358, 373, 388, 403, 418, 433)
ln_k    <- log(A_PRE) - EA_TRUE / (R_GAS * temps_K) + rnorm(length(temps_K), 0, 0.12)
df <- data.frame(temps_K, exp(ln_k))
names(df) <- c(TEMPERATURE, RATE)

# Plot: reads only df and the constants above
INV_T <- "10³/T (K⁻¹)"
LN_K  <- "ln(k)"
df[[INV_T]] <- 1000 / df[[TEMPERATURE]]
df[[LN_K]]  <- log(df[[RATE]])

# Arrhenius fit: slope = -Ea / (R * 1000), so Ea [kJ/mol] = -slope * R
fit   <- lm(reformulate(sprintf("`%s`", INV_T), sprintf("`%s`", LN_K)), data = df)
Ea_kJ <- -coef(fit)[[2]] * R_GAS
r_sq  <- summary(fit)$r.squared

# Annotations sit above the descending line, in the upper right
x_rng <- range(df[[INV_T]], na.rm = TRUE)
y_rng <- range(df[[LN_K]], na.rm = TRUE)
ann_x <- x_rng[2] - 0.03 * diff(x_rng)

label_ea <- sprintf("atop(slope == -E[a]/R, E[a] == %.1f~kJ~mol^{-1})", Ea_kJ)
label_r2 <- sprintf("R^2 == %.4f", r_sq)

# Secondary axis in K: round steps of 40 K plus the first round value above the hottest run
T_rng      <- range(df[[TEMPERATURE]], na.rm = TRUE)
sec_breaks <- c(seq(ceiling(T_rng[1] / 20) * 20, floor(T_rng[2] / 20) * 20, by = 40),
                ceiling(T_rng[2] / 20) * 20)

p <- ggplot(df, aes(x = .data[[INV_T]], y = .data[[LN_K]])) +
    geom_smooth(
        aes(color = "Arrhenius fit"),
        method    = "lm",
        formula   = y ~ x,
        se        = TRUE,
        fill      = alpha(IMPRINT_PALETTE[2], 0.15),
        linewidth = 1.2
    ) +
    geom_point(aes(color = "Measured k"), size = 4, shape = 16) +
    annotate(
        "label",
        x = ann_x, y = y_rng[2] - 0.08 * diff(y_rng),
        label = label_ea, parse = TRUE,
        hjust = 1, size = 3.5,
        color = INK, fill = ELEVATED_BG, linewidth = 0.2, border.colour = INK_SOFT
    ) +
    annotate(
        "label",
        x = ann_x, y = y_rng[2] - 0.30 * diff(y_rng),
        label = label_r2, parse = TRUE,
        hjust = 1, size = 3.5,
        color = INK, fill = ELEVATED_BG, linewidth = 0.2, border.colour = INK_SOFT
    ) +
    scale_color_manual(
        name   = NULL,
        values = c("Measured k" = IMPRINT_PALETTE[1], "Arrhenius fit" = IMPRINT_PALETTE[2]),
        breaks = c("Measured k", "Arrhenius fit")
    ) +
    scale_x_continuous(
        sec.axis = sec_axis(
            transform = ~ 1000 / .,
            name      = TEMPERATURE,
            breaks    = sec_breaks
        )
    ) +
    labs(
        x     = INV_T,
        y     = LN_K,
        title = "line-arrhenius · r · ggplot2 · anyplot.ai"
    ) +
    theme_minimal(base_size = 8) +
    theme(
        plot.background        = element_rect(fill = PAGE_BG, color = PAGE_BG),
        panel.background       = element_rect(fill = PAGE_BG, color = NA),
        panel.grid.major       = element_line(color = GRID, linewidth = 0.3),
        panel.grid.minor       = element_blank(),
        panel.border           = element_blank(),
        axis.line.x.bottom     = element_line(color = INK_SOFT, linewidth = 0.5),
        axis.line.x.top        = element_line(color = INK_SOFT, linewidth = 0.5),
        axis.line.y.left       = element_line(color = INK_SOFT, linewidth = 0.5),
        axis.ticks             = element_line(color = INK_SOFT),
        axis.title             = element_text(color = INK, size = 10),
        axis.text              = element_text(color = INK_SOFT, size = 8),
        plot.title             = element_text(color = INK, size = 12, hjust = 0),
        legend.position        = "inside",
        legend.position.inside = c(0.10, 0.12),
        legend.justification   = c(0, 0),
        legend.background      = element_rect(fill = ELEVATED_BG, color = INK_SOFT, linewidth = 0.3),
        legend.text            = element_text(color = INK_SOFT, size = 8),
        legend.title           = element_blank(),
        legend.key             = element_blank(),
        legend.key.width       = unit(1.2, "cm")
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
