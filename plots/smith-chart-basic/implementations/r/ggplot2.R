#' anyplot.ai
#' smith-chart-basic: Smith Chart for RF/Impedance
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(ragg)

# --- Theme tokens -----------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
# Imprint palette
IMPRINT   <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
               "#AE3030", "#2ABCCD", "#954477", "#99B314")

# --- Constants --------------------------------------------------------------
VSWR_REF <- 2     # VSWR of the reference circle
R_VALS   <- c(0, 0.2, 0.5, 1, 2, 5)    # constant-resistance circles
X_VALS   <- c(0.2, 0.5, 1, 2, 5)       # constant-reactance arcs (both signs)

# Columns: set these to your table's column names
FREQ   <- "frequency"   # role: frequency
Z_REAL <- "z_real"      # role: z_real
Z_IMAG <- "z_imag"      # role: z_imag
Z0     <- "z0"          # role: z0

# Data: replace this block with your own table, for example df <- read.csv("s11.csv", check.names = FALSE)
set.seed(42)
freq_hz <- seq(1e9, 3e9, length.out = 80)
omega   <- 2 * pi * freq_hz
L_ant   <- 5e-9
C_ant   <- 1 / ((2 * pi * 2e9)^2 * L_ant)   # series RLC antenna resonant at 2 GHz
df <- tibble::tibble(
  !!FREQ   := freq_hz,
  !!Z_REAL := 45,
  !!Z_IMAG := omega * L_ant - 1 / (omega * C_ant),
  !!Z0     := 50
)

# Plot: reads only df and the constants above
theta <- seq(0, 2 * pi, length.out = 361)

# Normalised impedance and reflection coefficient Gamma = (z - 1) / (z + 1)
zr       <- df[[Z_REAL]] / df[[Z0]]
zx       <- df[[Z_IMAG]] / df[[Z0]]
denom    <- (zr + 1)^2 + zx^2
locus    <- data.frame(
  gre  = ((zr - 1) * (zr + 1) + zx^2) / denom,
  gim  = 2 * zx / denom,
  freq = df[[FREQ]] / 1e9
)

# Outer unit circle (|Gamma| = 1 boundary)
outer_circle <- data.frame(x = cos(theta), y = sin(theta))

# Constant resistance circles: centre r/(1+r), radius 1/(1+r)
r_circles <- do.call(rbind, lapply(R_VALS, function(r) {
  data.frame(
    x   = r / (1 + r) + cos(theta) / (1 + r),
    y   = sin(theta) / (1 + r),
    grp = paste0("r", r)
  )
}))

# Constant reactance arcs: centre (1, 1/x), radius 1/|x|, clipped to the unit disc
x_arcs <- do.call(rbind, lapply(c(X_VALS, -X_VALS), function(x) {
  pts_x  <- 1 + abs(1 / x) * cos(theta)
  pts_y  <- 1 / x + abs(1 / x) * sin(theta)
  inside <- (pts_x^2 + pts_y^2) <= 1.001
  data.frame(x = pts_x[inside], y = pts_y[inside], grp = paste0("x", x))
}))

# VSWR circle: |Gamma| = (VSWR - 1) / (VSWR + 1)
vswr_rad    <- (VSWR_REF - 1) / (VSWR_REF + 1)
vswr_circle <- data.frame(x = vswr_rad * cos(theta), y = vswr_rad * sin(theta))

# Frequency labels: first point, resonance (best match), last point
n_loc       <- nrow(locus)
label_pts   <- locus[c(1, which.min(locus$gre^2 + locus$gim^2), n_loc), ]
label_pts$lbl <- sprintf("%g GHz", round(label_pts$freq, 1))
label_pts$lbl[2] <- paste0(label_pts$lbl[2], "\n(res.)")

p <- ggplot() +
  # Grid: outer circle, constant-r circles, constant-x arcs, real axis
  geom_path(data = outer_circle, aes(x = x, y = y),
            color = INK_SOFT, linewidth = 0.7) +
  geom_path(data = r_circles, aes(x = x, y = y, group = grp),
            color = INK_SOFT, linewidth = 0.22, alpha = 0.65) +
  geom_path(data = x_arcs, aes(x = x, y = y, group = grp),
            color = INK_SOFT, linewidth = 0.22, alpha = 0.65) +
  geom_segment(aes(x = -1, xend = 1, y = 0, yend = 0),
               color = INK_SOFT, linewidth = 0.3) +
  # VSWR reference circle
  geom_path(data = vswr_circle, aes(x = x, y = y),
            color = IMPRINT[3], linewidth = 0.5, linetype = "dashed") +
  annotate("label", x = -0.36, y = -0.43, hjust = 0.5, lineheight = 0.9,
           label = sprintf("VSWR\n= %g", VSWR_REF), size = 3.8, color = IMPRINT[3],
           fill = PAGE_BG, linewidth = 0, label.padding = unit(0.12, "lines")) +
  # Matched-load centre marker
  geom_point(aes(x = 0, y = 0), color = INK_SOFT, size = 1.8, shape = 3) +
  # Impedance locus with start and end markers
  geom_path(data = locus, aes(x = gre, y = gim),
            color = IMPRINT[1], linewidth = 1.4) +
  geom_point(data = locus[c(1, n_loc), ], aes(x = gre, y = gim),
             color = IMPRINT[1], size = 3.5, shape = 16) +
  # Frequency labels
  geom_text(data = label_pts[c(1, 3), ], aes(x = gre, y = gim, label = lbl),
            color = INK, size = 3.8, hjust = -0.25, lineheight = 0.9) +
  geom_label(data = label_pts[2, ], aes(x = gre + 0.12, y = gim - 0.05, label = lbl),
             color = INK, size = 3.8, hjust = 0, vjust = 1, lineheight = 0.9,
             fill = PAGE_BG, linewidth = 0, label.padding = unit(0.12, "lines")) +
  # Resistance value labels just above the real axis, right of their own circle
  annotate("label", x = (R_VALS - 1) / (R_VALS + 1) + 0.02, y = 0.025,
           label = as.character(R_VALS), size = 3.4, color = INK_SOFT,
           fill = PAGE_BG, linewidth = 0, label.padding = unit(0.1, "lines"),
           hjust = 0, vjust = 0) +
  coord_fixed(xlim = c(-1.1, 1.1), ylim = c(-1.1, 1.1)) +
  labs(title = "smith-chart-basic · r · ggplot2 · anyplot.ai") +
  theme_void(base_size = 8) +
  theme(
    plot.background = element_rect(fill = PAGE_BG, color = PAGE_BG),
    plot.title      = element_text(color = INK, size = 12, hjust = 0.5,
                                   margin = margin(t = 6, b = 4)),
    plot.margin     = margin(6, 6, 6, 6)
  )

# --- Save -------------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)
