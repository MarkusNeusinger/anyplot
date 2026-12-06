#' anyplot.ai
#' histogram-capability: Process Capability Plot with Specification Limits
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(ragg)

# Theme tokens (Imprint palette — see prompts/default-style-guide.md)
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)

IMPRINT_PALETTE <- c(
  "#009E73",  # 1 — brand green  (histogram bars)
  "#C475FD",  # 2 — lavender
  "#4467A3",  # 3 — blue         (normal distribution curve)
  "#BD8233",  # 4 — ochre        (target line)
  "#AE3030",  # 5 — matte red    (LSL / USL spec limits)
  "#2ABCCD",  # 6 — cyan
  "#954477",  # 7 — rose
  "#99B314"   # 8 — lime
)

# Columns: set these to your table's column names
MEASUREMENT <- "Shaft Diameter (mm)"  # role: measurement
LSL         <- "LSL (mm)"             # role: lsl
USL         <- "USL (mm)"             # role: usl
TARGET      <- "Target (mm)"          # role: target

# Data: replace this block with your own table, for example df <- read.csv("shafts.csv", check.names = FALSE)
set.seed(42)
n_parts <- 200
df <- tibble::tibble(
  !!MEASUREMENT := rnorm(n_parts, mean = 10.01, sd = 0.012),
  !!LSL         := 9.95,
  !!USL         := 10.05,
  !!TARGET      := 10.00
)

# Plot: reads only df and the constants above
lsl    <- df[[LSL]][1]
usl    <- df[[USL]][1]
target <- df[[TARGET]][1]

# Capability indices computed from sample statistics
mu_hat    <- mean(df[[MEASUREMENT]], na.rm = TRUE)
sigma_hat <- sd(df[[MEASUREMENT]], na.rm = TRUE)
Cp  <- (usl - lsl) / (6 * sigma_hat)
Cpk <- min(
  (usl - mu_hat) / (3 * sigma_hat),
  (mu_hat - lsl) / (3 * sigma_hat)
)

# Peak of the fitted normal curve (used for annotation y-positioning)
max_dens <- dnorm(mu_hat, mean = mu_hat, sd = sigma_hat)

p <- ggplot(df, aes(x = .data[[MEASUREMENT]])) +
  # Histogram bars scaled to probability density
  geom_histogram(
    aes(y = after_stat(density)),
    binwidth  = (usl - lsl) / 25,
    boundary  = target,
    fill      = IMPRINT_PALETTE[1],
    color     = PAGE_BG,
    alpha     = 0.75,
    linewidth = 0.3
  ) +
  # Fitted normal distribution overlay
  stat_function(
    fun       = dnorm,
    args      = list(mean = mu_hat, sd = sigma_hat),
    color     = IMPRINT_PALETTE[3],
    linewidth = 1.2,
    n         = 512
  ) +
  # Specification limit lines (LSL and USL — semantic red for limits)
  geom_vline(
    xintercept = c(lsl, usl),
    color      = IMPRINT_PALETTE[5],
    linetype   = "dashed",
    linewidth  = 0.9
  ) +
  # Target / nominal value line
  geom_vline(
    xintercept = target,
    color      = IMPRINT_PALETTE[4],
    linetype   = "dotdash",
    linewidth  = 0.9
  ) +
  # LSL label — positioned to the right of the line (low-density tail)
  annotate("text",
    x = lsl, y = max_dens * 0.90,
    label = "LSL", color = IMPRINT_PALETTE[5],
    hjust = -0.15, size = 3.5, fontface = "bold"
  ) +
  # USL label — positioned to the left of the line
  annotate("text",
    x = usl, y = max_dens * 0.90,
    label = "USL", color = IMPRINT_PALETTE[5],
    hjust = 1.15, size = 3.5, fontface = "bold"
  ) +
  # Target label — positioned to the left of the line
  annotate("text",
    x = target, y = max_dens * 0.75,
    label = "Target", color = IMPRINT_PALETTE[4],
    hjust = 1.12, size = 3.5, fontface = "bold"
  ) +
  # Normal fit label — inline on the curve at the right tail
  annotate("text",
    x = mu_hat + 2.2 * sigma_hat, y = dnorm(mu_hat + 2.2 * sigma_hat, mu_hat, sigma_hat),
    label = "Normal fit", color = IMPRINT_PALETTE[3],
    hjust = 0, vjust = -0.4, size = 3.2, fontface = "italic"
  ) +
  # Cp / Cpk annotation box in the upper-right region
  annotate("label",
    x             = usl - 0.01 * (usl - lsl),
    y             = max_dens * 0.55,
    label         = sprintf("Cp  = %.2f\nCpk = %.2f", Cp, Cpk),
    color         = INK,
    fill          = ELEVATED_BG,
    hjust         = 1,
    linewidth     = 0.3,
    border.colour = INK_SOFT,
    size          = 3.8
  ) +
  labs(
    title = "Shaft Diameter · histogram-capability · r · ggplot2 · anyplot.ai",
    x     = MEASUREMENT,
    y     = "Density"
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background  = element_rect(fill = PAGE_BG,   color = PAGE_BG),
    panel.background = element_rect(fill = PAGE_BG,   color = NA),
    panel.grid.major = element_line(color = GRID, linewidth = 0.3),
    panel.grid.minor = element_blank(),
    panel.border     = element_blank(),
    axis.line        = element_line(color = INK_SOFT, linewidth = 0.4),
    axis.title       = element_text(color = INK,      size = 10),
    axis.text        = element_text(color = INK_SOFT, size = 8),
    plot.title       = element_text(color = INK,      size = 12,
                                    margin = margin(b = 10)),
    plot.margin      = margin(t = 15, r = 20, b = 10, l = 10)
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
