#' anyplot.ai
#' bland-altman-basic: Bland-Altman Agreement Plot
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 84/100 | Updated: 2026-12-06

library(ggplot2)
library(tibble)
library(ragg)
library(scales)

# --- Theme tokens -----------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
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
DEVICE_A <- "Device A (mmHg)"  # role: method1
DEVICE_B <- "Device B (mmHg)"  # role: method2

# Data
# Replace with your own table, e.g. df <- read.csv("sbp.csv", check.names = FALSE). Systolic blood pressure (mmHg) from two sphygmomanometers on 90 subjects
set.seed(42)
n <- 90
true_sbp <- rnorm(n, mean = 128, sd = 15)
df <- tibble(
  !!DEVICE_A := true_sbp + rnorm(n, mean = 0, sd = 4),
  !!DEVICE_B := true_sbp + rnorm(n, mean = 2.5, sd = 5)
)

# Plot
avg_sbp  <- (df[[DEVICE_A]] + df[[DEVICE_B]]) / 2
diff_sbp <- df[[DEVICE_A]] - df[[DEVICE_B]]

bias      <- mean(diff_sbp, na.rm = TRUE)
sd_diff   <- sd(diff_sbp, na.rm = TRUE)
loa_upper <- bias + 1.96 * sd_diff
loa_lower <- bias - 1.96 * sd_diff

pts <- tibble(avg = avg_sbp, diff = diff_sbp)
# Labels sit in the free strip to the right of the points, so no mark can touch them
label_x <- max(pts$avg, na.rm = TRUE) + 0.02 * diff(range(pts$avg, na.rm = TRUE))

p <- ggplot(pts, aes(x = avg, y = diff)) +
  geom_hline(yintercept = 0, color = INK_MUTED, linewidth = 0.4) +
  geom_hline(yintercept = bias, color = IMPRINT_PALETTE[3], linewidth = 1.1) +
  geom_hline(yintercept = c(loa_lower, loa_upper), color = IMPRINT_PALETTE[5],
             linewidth = 0.9, linetype = "dashed") +
  geom_point(color = IMPRINT_PALETTE[1], size = 2.5, alpha = 0.6) +
  annotate("text", x = label_x, y = bias, hjust = 0, vjust = -0.5, size = 4,
           color = INK, label = sprintf("Bias = %.1f", bias)) +
  annotate("text", x = label_x, y = loa_upper, hjust = 0, vjust = -0.5, size = 4,
           color = INK, label = sprintf("+1.96 SD = %.1f", loa_upper)) +
  annotate("text", x = label_x, y = loa_lower, hjust = 0, vjust = -0.5, size = 4,
           color = INK, label = sprintf("−1.96 SD = %.1f", loa_lower)) +
  scale_x_continuous(expand = expansion(mult = c(0.03, 0.34))) +
  labs(
    title = "bland-altman-basic · r · ggplot2 · anyplot.ai",
    x = "Mean of Device A and Device B (mmHg)",
    y = "Difference: Device A − Device B (mmHg)"
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major  = element_line(color = GRID, linewidth = 0.4),
    panel.grid.minor  = element_blank(),
    axis.line         = element_line(color = INK_SOFT, linewidth = 0.4),
    axis.ticks        = element_blank(),
    axis.title        = element_text(color = INK, size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    plot.title        = element_text(color = INK, size = 12, face = "bold"),
    plot.margin       = margin(t = 14, r = 24, b = 10, l = 10)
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
