#' anyplot.ai
#' heatmap-mandelbrot: Mandelbrot Set Fractal Visualization
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-11-28

library(ggplot2)
library(ragg)

# Theme tokens (Imprint palette)
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint sequential "fields" ramp (colored cells fill the plot), stops per theme
SEQ_FIELDS <- if (THEME == "light") {
    list(colours = c("#66E2B2", "#009E73", "#024582", "#351E45"), values = c(0, 0.369, 0.803, 1))
} else {
    list(colours = c("#404C02", "#009E73", "#CDD9FF"), values = c(0, 0.487, 1))
}

# Columns: names of the grid table
REAL   <- "real"           # role: extra
IMAG   <- "imag"           # role: extra
ESCAPE <- "escape_smooth"  # role: extra

# Data: replace this block with your own grid, for example df <- read.csv("grid.csv", check.names = FALSE)
MAX_ITER <- 200
NX       <- 1120
NY       <- 800  # NX : NY = 3.5 : 2.5, the aspect of the complex-plane window

x_seq <- seq(-2.5,  1.0,  length.out = NX)
y_seq <- seq(-1.25, 1.25, length.out = NY)

real_vec <- rep(x_seq, times = NY)
imag_vec <- rep(y_seq, each  = NX)

# Vectorized Mandelbrot iteration; the active set shrinks as points escape
zr      <- numeric(NX * NY)
zi      <- numeric(NX * NY)
escape  <- rep(NA_real_, NX * NY)  # NA = inside the set
log_mag <- rep(NA_real_, NX * NY)  # log2(log2(|z|)) at escape, for smooth coloring

for (i in seq_len(MAX_ITER)) {
    idx <- which(is.na(escape))
    if (length(idx) == 0L) break

    zr_new <- zr[idx]^2 - zi[idx]^2 + real_vec[idx]
    zi_new <- 2.0 * zr[idx] * zi[idx] + imag_vec[idx]
    zr[idx] <- zr_new
    zi[idx] <- zi_new

    mod_sq <- zr[idx]^2 + zi[idx]^2
    hit    <- mod_sq > 4.0
    if (any(hit)) {
        hit_idx         <- idx[hit]
        escape[hit_idx] <- as.numeric(i)
        # log2(0.5 * log2(|z|^2)) = log2(log2(|z|)), defined because |z|^2 > 4
        log_mag[hit_idx] <- log2(0.5 * log2(mod_sq[hit]))
    }
}

# Smooth escape count: escape + 1 - log2(log2(|z|)); interior stays NA
df <- tibble::tibble(
    !!REAL   := real_vec,
    !!IMAG   := imag_vec,
    !!ESCAPE := escape + 1.0 - log_mag
)

# Plot: reads only df and the constants above
TITLE <- "heatmap-mandelbrot · r · ggplot2 · anyplot.ai"

p <- ggplot(df, aes(x = .data[[REAL]], y = .data[[IMAG]], fill = .data[[ESCAPE]])) +
    geom_raster(interpolate = TRUE) +
    scale_fill_gradientn(
        colours  = SEQ_FIELDS$colours,
        values   = SEQ_FIELDS$values,
        na.value = "#050503",  # fixed dark interior independent of theme
        name     = "Escape iterations",
        trans    = "sqrt",  # spreads the boundary detail; the bar stays in iterations
        breaks   = c(10, 50, 100, 200),
        guide    = guide_colorbar(title.position = "top")
    ) +
    coord_fixed(ratio = 1) +
    labs(
        title = TITLE,
        x     = "Real axis",
        y     = "Imaginary axis"
    ) +
    theme_minimal(base_size = 8) +
    theme(
        plot.background   = element_rect(fill = PAGE_BG,     color = PAGE_BG),
        panel.background  = element_rect(fill = PAGE_BG,      color = NA),
        panel.grid.major  = element_blank(),
        panel.grid.minor  = element_blank(),
        panel.border      = element_blank(),
        axis.title        = element_text(color = INK,        size = 10),
        axis.text         = element_text(color = INK_SOFT,   size = 8),
        plot.title        = element_text(color = INK,        size = 12, face = "bold"),
        legend.background = element_rect(fill = ELEVATED_BG, color = INK_SOFT,
                                         linewidth = 0.3),
        legend.text       = element_text(color = INK_SOFT,   size = 8),
        legend.title      = element_text(color = INK,        size = 10),
        legend.key.width  = unit(0.25, "in"),
        legend.key.height = unit(0.4, "in"),  # colorbar length is 5 x key height
        plot.margin       = margin(12, 12, 12, 12)
    )

# Save — landscape canvas: width = 8, height = 4.5, dpi = 400 → 3200 × 1800 px
ggsave(
    filename = sprintf("plot-%s.png", THEME),
    plot     = p,
    device   = ragg::agg_png,
    width    = 8,
    height   = 4.5,
    units    = "in",
    dpi      = 400
)
