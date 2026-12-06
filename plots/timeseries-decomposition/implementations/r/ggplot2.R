#' anyplot.ai
#' timeseries-decomposition: Time Series Decomposition Plot
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-09-09

library(ggplot2)
library(dplyr)
library(ragg)

# --- Theme tokens -------------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"
# ggplot2 has no grid-alpha knob, so blend INK toward PAGE_BG by hand for a
# genuinely faint (~18%) gridline color instead of full-strength INK.
GRID_COLOR  <- colorRampPalette(c(PAGE_BG, INK))(100)[18]

# Imprint palette (see prompts/default-style-guide.md "Categorical Palette")
IMPRINT_PALETTE <- c(
  "#009E73", # 1 - brand green (Original)
  "#C475FD", # 2 - lavender (Trend)
  "#4467A3", # 3 - blue (Seasonal)
  "#BD8233", # 4
  "#AE3030", # 5
  "#2ABCCD", # 6
  "#954477", # 7
  "#99B314"  # 8
)

# Constants
PERIOD <- 12  # observations per seasonal cycle (monthly data)
COMPONENT_LEVELS <- c("Original", "Trend", "Seasonal", "Residual")

# Columns: set these to your table's column names
DATE  <- "Date"                       # role: date
VALUE <- "Retail Sales (thousands $)" # role: value

# Data: replace this block with your own table, for example df <- read.csv("sales.csv", check.names = FALSE)
set.seed(42)
n_months  <- 10 * 12
month_idx <- 0:(n_months - 1)
df <- tibble::tibble(
  !!DATE  := seq(as.Date("2015-01-01"), by = "month", length.out = n_months),
  !!VALUE := 520 + 7.5 * month_idx +
    65 * sin(2 * pi * month_idx / 12) + 30 * cos(2 * pi * month_idx / 6) +
    rnorm(n_months, mean = 0, sd = 22)
)

# Plot: reads only df and the constants above
# decompose() needs two full cycles and no gaps: shorten the cycle for short
# tables and bridge a missing value by interpolation for the fit only.
period  <- max(2, min(PERIOD, nrow(df) %/% 2))
fit_in  <- approx(seq_len(nrow(df)), df[[VALUE]], xout = seq_len(nrow(df)), rule = 2)$y
decomp  <- decompose(ts(fit_in, frequency = period), type = "additive")

components <- tibble::tibble(
  date      = rep(df[[DATE]], times = 4),
  component = factor(rep(COMPONENT_LEVELS, each = nrow(df)), levels = COMPONENT_LEVELS),
  value     = c(df[[VALUE]],as.numeric(decomp$trend),
                as.numeric(decomp$seasonal), as.numeric(decomp$random))
)

component_colors <- c(
  "Original" = IMPRINT_PALETTE[1],
  "Trend"    = IMPRINT_PALETTE[2],
  "Seasonal" = IMPRINT_PALETTE[3],
  "Residual" = INK_MUTED
)

zero_ref <- tibble::tibble(
  component = factor("Residual", levels = COMPONENT_LEVELS),
  yint      = 0
)

# --- Title (fontsize scaled to length; baseline adjusted for the narrower
#     6in square canvas vs. the 8in landscape canvas the 67-char/12pt
#     baseline was calibrated against, with an extra 0.85 trim so the title
#     sits comfortably inside the panel instead of pressing against it) ----
title_text        <- "timeseries-decomposition · r · ggplot2 · anyplot.ai"
title_len         <- nchar(title_text)
square_baseline   <- 67 * (6 / 8) * 0.85
title_fontsize    <- if (title_len > square_baseline) {
  round(12 * square_baseline / title_len)
} else {
  12
}
title_fontsize <- max(title_fontsize, 8)

# --- Plot -----------------------------------------------------------------------
p <- ggplot(components, aes(x = .data[["date"]], y = .data[["value"]], color = .data[["component"]])) +
  geom_line(
    data = filter(components, component %in% c("Original", "Trend", "Seasonal")),
    linewidth = 1.0
  ) +
  geom_hline(
    data = zero_ref, aes(yintercept = yint),
    color = INK_SOFT, linewidth = 0.4, linetype = "dashed"
  ) +
  geom_point(
    data = filter(components, component == "Residual"),
    size = 2.1, alpha = 0.75
  ) +
  facet_wrap(~component, ncol = 1, scales = "free_y") +
  scale_color_manual(values = component_colors, guide = "none") +
  scale_x_date(date_breaks = "2 years", date_labels = "%Y") +
  labs(
    title = title_text,
    x     = DATE,
    y     = VALUE
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background     = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background    = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.x  = element_blank(),
    panel.grid.minor    = element_blank(),
    panel.grid.major.y  = element_line(color = GRID_COLOR, linewidth = 0.25),
    panel.spacing       = unit(1.1, "lines"),
    strip.background    = element_rect(fill = ELEVATED_BG, color = NA),
    strip.text          = element_text(color = INK, size = 10, face = "bold"),
    axis.title          = element_text(color = INK, size = 10),
    axis.text           = element_text(color = INK_SOFT, size = 8),
    axis.line           = element_line(color = INK_SOFT),
    plot.title          = element_text(color = INK, size = title_fontsize, face = "bold"),
    legend.position      = "none"
  )

# --- Save -----------------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)
