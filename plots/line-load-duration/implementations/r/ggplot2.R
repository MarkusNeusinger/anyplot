#' anyplot.ai
#' line-load-duration: Load Duration Curve for Energy Systems
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-06-10

library(ggplot2)
library(scales)
library(ragg)

# --- Theme tokens -----------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"

# Imprint palette (canonical order)
IMPRINT_PALETTE <- c(
  "#009E73", "#C475FD", "#4467A3", "#BD8233",
  "#AE3030", "#2ABCCD", "#954477", "#99B314"
)

# Region colors: semantic mapping (stable base=green, moderate=ochre, high peak=red)
COL_BASE <- IMPRINT_PALETTE[1]  # #009E73 — green, stable base load (first series)
COL_INT  <- IMPRINT_PALETTE[4]  # #BD8233 — ochre, intermediate load
COL_PEAK <- IMPRINT_PALETTE[5]  # #AE3030 — matte red, peak demand

GRID_COLOR <- adjustcolor(INK, alpha.f = 0.12)

# Constants: generation capacity tiers (MW) that split the curve into regions
BASE_CAP <- 550
INT_CAP  <- 900

# Columns: set these to your table's column names
HOUR    <- "Hours per Year (sorted by descending load)"  # role: hour
LOAD_MW <- "Power Demand (MW)"                           # role: load_mw

# Data: replace this block with your own table, for example df <- read.csv("load.csv", check.names = FALSE)
set.seed(42)
n_hours <- 8760
t       <- seq(0, 2 * pi, length.out = n_hours)

# Synthetic annual load: base demand + seasonal cycle + random variation
load_raw <- 700 + 150 * cos(t + 0.3) + rnorm(n_hours, 0, 100)

# Add extreme peak events (heat waves, cold snaps)
spike_idx           <- sample(seq_len(n_hours), 450)
load_raw[spike_idx] <- load_raw[spike_idx] + runif(450, 80, 380)

# Sort descending — this defines the load duration curve
df <- tibble::tibble(
  !!HOUR    := 0:(n_hours - 1),
  !!LOAD_MW := sort(pmin(pmax(load_raw, 380), 1250), decreasing = TRUE)
)

# Plot: reads only df and the constants above
load      <- df[[LOAD_MW]]
n_rows    <- nrow(df)
last_hour <- max(df[[HOUR]], na.rm = TRUE)
peak_load <- max(load, na.rm = TRUE)

# Summary statistics
total_energy_twh <- round(sum(load, na.rm = TRUE) / 1e6, 2)

peak_hours <- sum(load > INT_CAP, na.rm = TRUE)
int_hours  <- sum(load > BASE_CAP & load <= INT_CAP, na.rm = TRUE)
base_hours <- sum(load <= BASE_CAP, na.rm = TRUE)

# X-midpoints for region labels (centered inside each region)
peak_x_mid <- peak_hours * 1.6
int_x_mid  <- peak_hours + int_hours / 2
base_x_mid <- peak_hours + int_hours + base_hours / 2

title_str  <- "Annual Load Duration Curve · line-load-duration · r · ggplot2 · anyplot.ai"
title_size <- max(7, round(12 * 67 / nchar(title_str)))

p <- ggplot(df, aes(x = .data[[HOUR]])) +
  # Fill regions stacked from bottom upward
  geom_ribbon(
    aes(ymin = 0, ymax = pmin(.data[[LOAD_MW]], BASE_CAP)),
    fill = COL_BASE, alpha = 0.5
  ) +
  geom_ribbon(
    aes(ymin = pmin(.data[[LOAD_MW]], BASE_CAP), ymax = pmin(.data[[LOAD_MW]], INT_CAP)),
    fill = COL_INT, alpha = 0.5
  ) +
  geom_ribbon(
    aes(ymin = pmin(.data[[LOAD_MW]], INT_CAP), ymax = .data[[LOAD_MW]]),
    fill = COL_PEAK, alpha = 0.5
  ) +
  # Load duration curve
  geom_line(aes(y = .data[[LOAD_MW]]), color = INK, linewidth = 0.9) +
  # Capacity threshold lines
  geom_hline(yintercept = BASE_CAP, linetype = "dashed",
             color = INK_SOFT, linewidth = 0.5) +
  geom_hline(yintercept = INT_CAP, linetype = "dashed",
             color = INK_SOFT, linewidth = 0.5) +
  # Region labels — centered inside each colored zone
  annotate("text", x = peak_x_mid,
           y = INT_CAP + (peak_load - INT_CAP) * 0.42,
           label = "Peak Load",
           color = INK, size = 3.8, hjust = 0.5, fontface = "bold") +
  annotate("text", x = int_x_mid,
           y = BASE_CAP + (INT_CAP - BASE_CAP) * 0.27,
           label = "Intermediate\nLoad",
           color = INK, size = 3.5, hjust = 0.5, fontface = "bold") +
  annotate("text", x = base_x_mid,
           y = BASE_CAP * 0.42,
           label = "Base Load",
           color = INK, size = 3.8, hjust = 0.5, fontface = "bold") +
  # Capacity tier labels (right-aligned near right edge, above each dashed line)
  annotate("text", x = last_hour * 0.991, y = BASE_CAP + peak_load * 0.024,
           label = sprintf("Base: %d MW", BASE_CAP),
           color = INK_MUTED, size = 2.8, hjust = 1) +
  annotate("text", x = last_hour * 0.991, y = INT_CAP + peak_load * 0.024,
           label = sprintf("Intermediate: %d MW", INT_CAP),
           color = INK_MUTED, size = 2.8, hjust = 1) +
  # Total annual energy — upper-right empty space (above the curve at high x)
  annotate("text", x = last_hour * 0.776, y = peak_load * 0.896,
           label = sprintf("Annual Energy\n%.2f TWh", total_energy_twh),
           color = INK_MUTED, size = 3.2, hjust = 0.5) +
  # Scales
  scale_x_continuous(
    breaks = c(seq(0, last_hour, by = 2000), n_rows),
    labels = scales::comma,
    expand = expansion(mult = c(0.005, 0.02))
  ) +
  scale_y_continuous(
    labels = scales::comma,
    expand = expansion(mult = c(0, 0.1))
  ) +
  expand_limits(y = 0) +
  labs(x = HOUR, y = LOAD_MW, title = title_str) +
  # Theme
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.y = element_line(color = GRID_COLOR, linewidth = 0.3),
    panel.grid.major.x = element_blank(),
    panel.grid.minor   = element_blank(),
    panel.border       = element_blank(),
    axis.line          = element_line(color = INK_SOFT, linewidth = 0.4),
    axis.title         = element_text(color = INK,      size = 10),
    axis.text          = element_text(color = INK_SOFT, size = 8),
    plot.title         = element_text(color = INK,      size = title_size,
                                      face = "bold",
                                      margin = margin(b = 10)),
    plot.margin        = margin(t = 15, r = 20, b = 10, l = 10, unit = "pt"),
    legend.position    = "none"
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
