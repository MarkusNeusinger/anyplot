#' anyplot.ai
#' line-load-duration: Load Duration Curve for Energy Systems
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Updated: 2026-12-07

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
GRID_COLOR  <- adjustcolor(INK, alpha.f = 0.12)

# Imprint palette (hybrid-v3 canonical order)
IMPRINT_PALETTE <- c(
  "#009E73", "#C475FD", "#4467A3", "#BD8233",
  "#AE3030", "#2ABCCD", "#954477", "#99B314"
)

# Imprint sequential ramp, marks stops: the three load tiers are ordered
# categories, so they take three steps of one ramp, low to high load
SEQ_MARKS <- if (THEME == "light") {
  list(colours = c("#009E73", "#024582", "#351E45"), values = c(0, 0.687, 1))
} else {
  list(colours = c("#6F7E20", "#009E73", "#CDD9FF"), values = c(0, 0.21, 1))
}
TIER_COLOURS <- scales::gradient_n_pal(SEQ_MARKS$colours, SEQ_MARKS$values)(c(0.02, 0.45, 0.9))

# Constants: generation capacity tiers (MW)
BASE_CAP <- 550
INT_CAP  <- 900

# Columns: set these to your table's column names
HOUR <- "Hours per Year (sorted by descending load)"  # role: hour
LOAD <- "Power Demand (MW)"                           # role: load_mw

# Data: replace this block with your own table, for example df <- read.csv("load.csv", check.names = FALSE)
set.seed(42)
n_hours <- 8760
t       <- seq(0, 2 * pi, length.out = n_hours)

# Synthetic annual load: base demand + seasonal cycle + random variation
load_raw <- 700 + 150 * cos(t + 0.3) + rnorm(n_hours, 0, 100)

# Extreme peak events (heat waves, cold snaps)
spike_idx           <- sample(seq_len(n_hours), 450)
load_raw[spike_idx] <- load_raw[spike_idx] + runif(450, 80, 380)

# Sorted descending: this defines the load duration curve
df <- tibble::tibble(
  !!HOUR := 0:(n_hours - 1),
  !!LOAD := sort(pmin(pmax(load_raw, 380), 1250), decreasing = TRUE)
)

# Plot: reads only df and the constants above
hours <- df[[HOUR]]
load  <- df[[LOAD]]

total_energy_twh <- round(sum(load, na.rm = TRUE) / 1e6, 2)
peak_hours <- sum(load > INT_CAP, na.rm = TRUE)
int_hours  <- sum(load > BASE_CAP & load <= INT_CAP, na.rm = TRUE)
base_start <- peak_hours + int_hours
x_max      <- max(hours, na.rm = TRUE)
y_max      <- max(load, na.rm = TRUE)

# Region labels sit on the page or inside their band, clear of the curve
int_x    <- peak_hours + 0.04 * x_max
int_y    <- BASE_CAP + 0.2 * (INT_CAP - BASE_CAP)

title_str  <- "Annual Load Duration Curve · line-load-duration · r · ggplot2 · anyplot.ai"
title_size <- max(7, round(12 * 67 / nchar(title_str)))

p <- ggplot(df, aes(x = .data[[HOUR]])) +
  # Fill regions stacked from bottom upward
  geom_ribbon(
    aes(ymin = 0, ymax = pmin(.data[[LOAD]], BASE_CAP)),
    fill = TIER_COLOURS[1], alpha = 0.55
  ) +
  geom_ribbon(
    aes(ymin = pmin(.data[[LOAD]], BASE_CAP), ymax = pmin(.data[[LOAD]], INT_CAP)),
    fill = TIER_COLOURS[2], alpha = 0.55
  ) +
  geom_ribbon(
    aes(ymin = pmin(.data[[LOAD]], INT_CAP), ymax = .data[[LOAD]]),
    fill = TIER_COLOURS[3], alpha = 0.55
  ) +
  # Load duration curve
  geom_line(aes(y = .data[[LOAD]]), color = INK, linewidth = 0.9) +
  # Capacity threshold lines
  geom_hline(yintercept = c(BASE_CAP, INT_CAP), linetype = "dashed",
             color = INK_SOFT, linewidth = 0.5) +
  # Region labels
  annotate("text", x = peak_hours + 0.02 * x_max, y = INT_CAP + 0.55 * (y_max - INT_CAP),
           label = "Peak Load", color = INK, size = 3.8, hjust = 0, fontface = "bold") +
  annotate("text", x = int_x, y = int_y,
           label = "Intermediate Load", color = INK, size = 3.5, hjust = 0,
           fontface = "bold") +
  annotate("text", x = base_start + 0.5 * (x_max - base_start), y = BASE_CAP * 0.42,
           label = "Base Load", color = INK, size = 3.8, hjust = 0.5, fontface = "bold") +
  # Capacity tier labels, right-aligned above each dashed line
  annotate("text", x = 0.99 * x_max, y = BASE_CAP + 30,
           label = sprintf("Base: %d MW", BASE_CAP),
           color = INK_MUTED, size = 2.8, hjust = 1) +
  annotate("text", x = 0.99 * x_max, y = INT_CAP + 30,
           label = sprintf("Intermediate: %d MW", INT_CAP),
           color = INK_MUTED, size = 2.8, hjust = 1) +
  # Total annual energy in the empty space above the curve
  annotate("text", x = 0.78 * x_max, y = INT_CAP + 0.6 * (y_max - INT_CAP),
           label = sprintf("Annual Energy\n%.2f TWh", total_energy_twh),
           color = INK_MUTED, size = 3.2, hjust = 0.5) +
  scale_x_continuous(
    breaks = scales::breaks_extended(n = 6),
    labels = scales::comma,
    expand = expansion(mult = c(0.005, 0.02))
  ) +
  scale_y_continuous(
    breaks = scales::breaks_width(200),
    labels = scales::comma,
    expand = expansion(mult = c(0, 0.1))
  ) +
  labs(x = HOUR, y = LOAD, title = title_str) +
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
