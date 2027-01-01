#' anyplot.ai
#' line-growth-percentile: Pediatric Growth Chart with Percentile Curves
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"
GRID        <- alpha(INK, 0.15)
GRID_MINOR  <- alpha(INK, 0.05)

# Imprint palette
IMPRINT_PALETTE <- c(
  "#009E73",  # 1 — brand green (first categorical series)
  "#C475FD",  # 2 — lavender
  "#4467A3",  # 3 — blue
  "#BD8233",  # 4 — ochre
  "#AE3030",  # 5 — matte red
  "#2ABCCD",  # 6 — cyan
  "#954477",  # 7 — rose
  "#99B314"   # 8 — lime
)
BRAND <- IMPRINT_PALETTE[1]  # #009E73 — patient data (contrasting color)
ROSE  <- IMPRINT_PALETTE[7]  # #954477 — girls' reference percentile bands

# Columns: set these to your table's column names
AGE         <- "Age (months)"                                   # role: age_months
PERCENTILES <- c("P3", "P10", "P25", "P50", "P75", "P90", "P97")  # role: percentile_
WEIGHT      <- "Weight (kg)"                                    # role: measurement
PATIENT_AGE <- "Patient age (months)"                           # role: patient_age
PATIENT_WT  <- "Patient weight (kg)"                            # role: patient_value

# Data: synthetic weight-for-age for girls, 0-60 months, close to the WHO reference; replace with your own table
set.seed(42)
age_months   <- 0:60
z_scores     <- c(-1.880, -1.280, -0.675, 0, 0.675, 1.280, 1.880)
p50_fn       <- splinefun(c(0, 1, 3, 6, 12, 24, 36, 48, 60),
                          c(3.2, 4.2, 5.8, 7.3, 8.9, 11.5, 13.9, 16.1, 18.2), method = "monoH.FC")
spread_fn    <- function(t) 0.121 + 0.032 * exp(-t / 5) + 0.028 * (t / 60)^3
pct_fn       <- function(t, z) p50_fn(t) * (1 - 0.3 * spread_fn(t) * z)^(-1 / 0.3)  # skewed: wider above the median
patient_ages <- c(0, 2, 4, 6, 9, 12, 15, 18, 24, 30, 36, 42, 48, 54, 60)
patient_wt   <- pct_fn(patient_ages, -0.35) * (1 + rnorm(length(patient_ages), 0, 0.008))
visit        <- match(age_months, patient_ages)
curves       <- outer(age_months, z_scores, pct_fn)
colnames(curves) <- PERCENTILES
df <- tibble::tibble(
  !!AGE         := age_months,
  tibble::as_tibble(curves),
  !!WEIGHT      := curves[, 4],
  !!PATIENT_AGE := ifelse(is.na(visit), NA, age_months),
  !!PATIENT_WT  := patient_wt[visit]
)

# Plot
patient_df <- df[!is.na(df[[PATIENT_WT]]), ]
last       <- df[nrow(df), ]
label_df   <- data.frame(
  x     = max(df[[AGE]]) * 1.025,
  y     = unlist(last[PERCENTILES], use.names = FALSE),
  label = PERCENTILES
)
plot_title <- "line-growth-percentile · r · ggplot2 · anyplot.ai"

band  <- function(lo, hi, a) geom_ribbon(aes(ymin = .data[[lo]], ymax = .data[[hi]]), fill = ROSE, alpha = a)
edge  <- function(col, lw, a) geom_line(aes(y = .data[[col]]), color = ROSE, linewidth = lw, alpha = a)

p <- ggplot(df, aes(x = .data[[AGE]])) +
  # Percentile bands: graduated intensity (darker at extremes, lighter near median)
  band(PERCENTILES[1], PERCENTILES[2], 0.45) + band(PERCENTILES[6], PERCENTILES[7], 0.45) +
  band(PERCENTILES[2], PERCENTILES[3], 0.28) + band(PERCENTILES[5], PERCENTILES[6], 0.28) +
  band(PERCENTILES[3], PERCENTILES[5], 0.12) +
  edge(PERCENTILES[1], 0.4, 0.6) + edge(PERCENTILES[2], 0.4, 0.6) + edge(PERCENTILES[3], 0.4, 0.6) +
  edge(PERCENTILES[5], 0.4, 0.6) + edge(PERCENTILES[6], 0.4, 0.6) + edge(PERCENTILES[7], 0.4, 0.6) +
  # Emphasized median
  edge(PERCENTILES[4], 1.4, 1) +
  # Patient measurements: connected markers in brand green
  geom_line(data = patient_df, aes(x = .data[[PATIENT_AGE]], y = .data[[PATIENT_WT]]), color = BRAND, linewidth = 1.2) +
  geom_point(data = patient_df, aes(x = .data[[PATIENT_AGE]], y = .data[[PATIENT_WT]]), color = BRAND, size = 2.5, shape = 16) +
  # Direct label for the patient series
  geom_label(data = patient_df[ceiling(nrow(patient_df) * 0.75), ],
             aes(x = .data[[PATIENT_AGE]], y = .data[[PATIENT_WT]], label = "Patient"),
             color = BRAND, fill = PAGE_BG, linewidth = 0, size = 3.6, fontface = "bold",
             nudge_y = -1.3, label.padding = unit(0.15, "lines")) +
  # Right-margin percentile labels (clip = "off" draws them past the panel edge)
  geom_text(data = label_df, aes(x = x, y = y, label = label),
            color = INK_MUTED, size = 3.4, hjust = 0, inherit.aes = FALSE) +
  scale_x_continuous(
    breaks = scales::breaks_width(12),
    labels = \(b) ifelse(b == 0, "Birth", paste0(b / 12, " yr"))
  ) +
  scale_y_continuous(
    breaks       = scales::breaks_width(5),
    minor_breaks = scales::breaks_width(2.5),
    limits       = c(NA, ceiling(max(df[[PERCENTILES[7]]], na.rm = TRUE) / 5) * 5),
    expand       = expansion(mult = c(0.02, 0))
  ) +
  labs(title = plot_title, x = "Age", y = WEIGHT) +
  coord_cartesian(xlim = range(df[[AGE]]), expand = FALSE, clip = "off") +
  theme_minimal(base_size = 8) +
  theme(
    plot.background  = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major = element_line(color = GRID, linewidth = 0.3),
    panel.grid.minor = element_line(color = GRID_MINOR, linewidth = 0.15),
    panel.border     = element_blank(),
    axis.line        = element_line(color = INK_SOFT, linewidth = 0.4),
    axis.title       = element_text(color = INK,      size = 10),
    axis.text        = element_text(color = INK_SOFT, size = 8),
    plot.title       = element_text(color = INK,      size = 12, face = "bold"),
    plot.margin      = margin(t = 10, r = 60, b = 10, l = 10, unit = "pt"),
    legend.position  = "none"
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
