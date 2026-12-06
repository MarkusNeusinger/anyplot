#' anyplot.ai
#' acf-pacf: Autocorrelation and Partial Autocorrelation (ACF/PACF) Plot
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(ragg)

# Theme tokens — Imprint palette (see prompts/default-style-guide.md)
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"
GRID        <- alpha(INK, 0.15)  # INK at 15 %, the style guide grid tone

IMPRINT_PALETTE <- c(
  "#009E73",  # 1 — brand green (first series)
  "#C475FD",  # 2 — lavender
  "#4467A3",  # 3 — blue
  "#BD8233",  # 4 — ochre
  "#AE3030",  # 5 — matte red
  "#2ABCCD",  # 6 — cyan
  "#954477",  # 7 — rose
  "#99B314"   # 8 — lime
)

# Constants
MAX_LAG     <- 36    # lags shown, within the spec's 30-40
CI_Z        <- 1.96  # 95 % confidence bound: +/- CI_Z / sqrt(N)
LAG         <- "Lag"
CORRELATION <- "Autocorrelation"
FUNCTION    <- "Function"
SIGNIFICANT <- "Significant"

# Columns: set these to your table's column names
VALUE <- "Daily temperature anomaly (°C)"  # role: value

# Data: replace this block with your own table, for example df <- read.csv("series.csv", check.names = FALSE)
# Daily temperature anomalies as an AR(2) series (phi1 = 0.7, phi2 = -0.3): ACF decays, PACF cuts off after lag 2
set.seed(42)
df <- tibble::tibble(
  !!VALUE := as.numeric(arima.sim(model = list(ar = c(0.7, -0.3)), n = 300, sd = 0.5))
)

# Plot: reads only df and the constants above
series  <- df[[VALUE]]
ci      <- CI_Z / sqrt(sum(!is.na(series)))
acf_out  <- acf(series,  lag.max = MAX_LAG, plot = FALSE, na.action = na.pass)
pacf_out <- pacf(series, lag.max = MAX_LAG, plot = FALSE, na.action = na.pass)
corr_df <- rbind(
  tibble::tibble(!!LAG := as.numeric(acf_out$lag),  !!CORRELATION := as.numeric(acf_out$acf),  !!FUNCTION := "ACF"),
  tibble::tibble(!!LAG := as.numeric(pacf_out$lag), !!CORRELATION := as.numeric(pacf_out$acf), !!FUNCTION := "PACF")
)
corr_df[[FUNCTION]]    <- factor(corr_df[[FUNCTION]], levels = c("ACF", "PACF"))
corr_df[[SIGNIFICANT]] <- abs(corr_df[[CORRELATION]]) > ci

p <- ggplot(corr_df, aes(x = .data[[LAG]], y = .data[[CORRELATION]])) +
  geom_hline(yintercept = 0,   color = INK_SOFT,  linewidth = 0.4) +
  geom_hline(yintercept =  ci, color = INK_MUTED, linetype = "dashed", linewidth = 0.5) +
  geom_hline(yintercept = -ci, color = INK_MUTED, linetype = "dashed", linewidth = 0.5) +
  geom_segment(
    aes(xend = .data[[LAG]], yend = 0, color = .data[[SIGNIFICANT]]),
    linewidth = 1.2
  ) +
  scale_color_manual(
    values = c("TRUE" = IMPRINT_PALETTE[1], "FALSE" = INK_MUTED),
    guide  = "none"
  ) +
  facet_wrap(vars(.data[[FUNCTION]]), ncol = 1, scales = "free_y", strip.position = "left") +
  scale_x_continuous(breaks = scales::breaks_width(5)) +
  labs(
    x       = LAG,
    y       = NULL,
    title   = "acf-pacf · r · ggplot2 · anyplot.ai",
    caption = "Dashed lines: 95 % confidence bounds (±1.96/√N). Green stems fall outside the bounds."
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background  = element_rect(fill = PAGE_BG,     color = PAGE_BG),
    panel.background = element_rect(fill = PAGE_BG,     color = NA),
    panel.grid.major = element_line(color = GRID,       linewidth = 0.3),
    panel.grid.minor = element_blank(),
    panel.border          = element_blank(),
    axis.line.x.bottom    = element_line(color = INK_SOFT, linewidth = 0.4),
    axis.line.y.left      = element_line(color = INK_SOFT, linewidth = 0.4),
    axis.title       = element_text(color = INK,        size = 10),
    axis.text        = element_text(color = INK_SOFT,   size = 8),
    plot.title       = element_text(color = INK,        size = 12,
                                    margin = margin(b = 8)),
    strip.placement  = "outside",
    plot.caption     = element_text(color = INK_SOFT,   size = 8, hjust = 0,
                                    margin = margin(t = 8)),
    plot.caption.position = "plot",
    strip.text       = element_text(color = INK,        size = 10, face = "bold"),
    strip.background = element_rect(fill = ELEVATED_BG, color = INK_SOFT, linewidth = 0.4),
    plot.margin      = margin(t = 12, r = 12, b = 12, l = 12)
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
