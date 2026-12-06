#' anyplot.ai
#' spectrum-nmr: NMR Spectrum (Nuclear Magnetic Resonance)
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 86/100 | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens (Imprint palette, theme-adaptive chrome)
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
CHEMICAL_SHIFT <- "Chemical Shift (δ, ppm)"  # role: chemical_shift
INTENSITY      <- "Intensity (a.u.)"         # role: intensity

# Data: replace this block with your own table, for example df <- read.csv("spectrum.csv", check.names = FALSE)
# Simulated 1H NMR spectrum of ethanol (CH3CH2OH) at 400 MHz
set.seed(42)
ppm <- seq(5.2, -0.5, length.out = 7000)

# J-coupling constant: 7 Hz at 400 MHz = 0.0175 ppm
J        <- 0.0175
hw_sharp <- 0.004   # sharp peak half-width (ppm)
hw_broad <- 0.030   # broad OH singlet half-width (ppm)

# One row per resonance line: position, height, half-width
lines <- tibble::tibble(
  center = c(1.17 - J, 1.17, 1.17 + J,                                   # CH3 triplet, 1:2:1
             3.69 - 1.5 * J, 3.69 - 0.5 * J, 3.69 + 0.5 * J, 3.69 + 1.5 * J,  # CH2 quartet, 1:3:3:1
             2.60,                                                        # OH singlet (broad)
             0.00),                                                       # TMS reference
  height = c(0.55, 1.10, 0.55, 0.22, 0.65, 0.65, 0.22, 0.35, 0.40),
  hw     = c(rep(hw_sharp, 7), hw_broad, hw_sharp)
)

intensity <- rowSums(mapply(
  function(c0, h, w) h * (w / 2)^2 / ((ppm - c0)^2 + (w / 2)^2),
  lines$center, lines$height, lines$hw
))
intensity <- pmax(intensity + rnorm(length(ppm), 0, 0.003), 0)

df <- tibble::tibble(
  !!CHEMICAL_SHIFT := ppm,
  !!INTENSITY      := intensity
)

# Plot
signals <- tibble::tibble(
  shift = c(1.17, 3.69, 2.60, 0.00),
  text  = c("CH₃  1.17 ppm\ntriplet  (3H)", "CH₂  3.69 ppm\nquartet  (2H)",
            "OH  2.60 ppm\nsinglet  (1H)", "TMS  0.00 ppm\n(reference)")
)
peak_top <- max(df[[INTENSITY]], na.rm = TRUE)
# Label sits just above the tallest point within 0.1 ppm of its signal
signals$top <- vapply(signals$shift, function(s) {
  max(df[[INTENSITY]][abs(df[[CHEMICAL_SHIFT]] - s) < 0.1], na.rm = TRUE)
}, numeric(1))
signals$label_y <- signals$top + 0.1 * peak_top

plot_title <- "Ethanol ¹H NMR · spectrum-nmr · r · ggplot2 · anyplot.ai"
title_size <- max(8, round(12 * min(1.0, 67 / nchar(plot_title))))

p <- ggplot(df, aes(x = .data[[CHEMICAL_SHIFT]], y = .data[[INTENSITY]])) +
  geom_hline(yintercept = 0, color = INK_SOFT, linewidth = 0.35) +
  geom_line(color = IMPRINT_PALETTE[1], linewidth = 0.7) +
  geom_label(data = signals, aes(x = shift, y = label_y, label = text),
             inherit.aes = FALSE, color = INK_MUTED, fill = PAGE_BG,
             linewidth = 0, size = 3.2, vjust = 0, lineheight = 0.9) +
  scale_x_reverse(breaks = scales::breaks_width(1)) +
  scale_y_continuous(
    limits = c(-0.02 * peak_top, peak_top * 1.45),
    breaks = c(0, 0.5, 1.0),
    expand = c(0, 0)
  ) +
  labs(title = plot_title, x = CHEMICAL_SHIFT, y = INTENSITY) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major  = element_blank(),
    panel.grid.minor  = element_blank(),
    panel.border      = element_blank(),
    axis.line         = element_line(color = INK_SOFT, linewidth = 0.5),
    axis.title        = element_text(color = INK, size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    plot.title        = element_text(color = INK, size = title_size, face = "bold"),
    plot.margin       = margin(20, 30, 15, 20, unit = "pt")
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
