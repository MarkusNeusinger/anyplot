#' anyplot.ai
#' bifurcation-basic: Bifurcation Diagram for Dynamical Systems
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(ragg)

# Theme tokens (Imprint palette — see prompts/default-style-guide.md)
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"
GRID        <- alpha(INK, 0.15)

# Imprint palette
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants: period-doubling points of the logistic map
BIF_R     <- c(3.0, 3.449, 3.544)
BIF_LABEL <- c("r ≈ 3.0\nperiod-2", "r ≈ 3.449\nperiod-4", "r ≈ 3.544\nperiod-8")
BIF_LIFT  <- c(0.04, 0.04, 0.04)  # label height as a share of the state range
BIF_SIDE  <- c(-1, -1, 1)         # label left (-1) or right (1) of its line, clear of the dashes

# Columns: set these to your table's column names
PARAMETER <- "Growth Rate Parameter (r)"  # role: parameter
STATE     <- "Population (x)"             # role: state

# Data: replace this block with your own table, for example df <- read.csv("orbits.csv", check.names = FALSE)
# Logistic map x(n+1) = r * x(n) * (1 - x(n)); 3000 transient steps discarded, next 200 recorded
r_values  <- seq(2.5, 4.0, length.out = 1000)
n_discard <- 3000
n_keep    <- 200
r_vec <- numeric(length(r_values) * n_keep)
x_vec <- numeric(length(r_values) * n_keep)
for (i in seq_along(r_values)) {
  r <- r_values[i]
  x <- 0.5
  for (j in seq_len(n_discard)) {
    x <- r * x * (1.0 - x)
  }
  for (j in seq_len(n_keep)) {
    x <- r * x * (1.0 - x)
    idx <- (i - 1L) * n_keep + j
    r_vec[idx] <- r
    x_vec[idx] <- x
  }
}
df <- tibble::tibble(
  !!PARAMETER := r_vec,
  !!STATE     := x_vec
)

# Plot: reads only df and the constants above
title_str <- "bifurcation-basic · r · ggplot2 · anyplot.ai"
title_fs  <- max(8L, round(12.0 * min(1.0, 67.0 / nchar(title_str))))

x_range <- range(df[[PARAMETER]], na.rm = TRUE)
y_range <- range(df[[STATE]], na.rm = TRUE)
bif_y   <- y_range[1] + BIF_LIFT * diff(y_range)

# Point size and opacity: 0.05 mm at 50 % for the 200,000-row sample; a table with far fewer rows gets larger, stronger points
thin      <- max(1, sqrt(200000 / nrow(df)))
pt_size   <- 0.05 * thin
pt_alpha  <- min(1, 0.5 * thin)

p <- ggplot(df, aes(x = .data[[PARAMETER]], y = .data[[STATE]])) +
  geom_point(
    size  = pt_size,
    alpha = pt_alpha,
    color = IMPRINT_PALETTE[1],
    shape = 16
  ) +
  geom_vline(
    xintercept = BIF_R,
    color      = INK_SOFT,
    linewidth  = 0.35,
    linetype   = "dashed"
  ) +
  annotate(
    "text",
    x          = BIF_R + BIF_SIDE * 0.015 * diff(x_range),
    y          = bif_y,
    label      = BIF_LABEL,
    size       = 3.6,
    color      = INK_MUTED,
    hjust      = ifelse(BIF_SIDE < 0, 1, 0),
    vjust      = 0,
    lineheight = 0.9
  ) +
  labs(title = title_str, x = PARAMETER, y = STATE) +
  scale_x_continuous(
    breaks = seq(floor(x_range[1] * 4) / 4, x_range[2], by = 0.25),
    expand = expansion(mult = 0.02)
  ) +
  scale_y_continuous(
    breaks = seq(0, 1, by = 0.2),
    expand = expansion(mult = 0.02)
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background  = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major = element_line(color = GRID, linewidth = 0.3),
    panel.grid.minor = element_blank(),
    panel.border     = element_blank(),
    axis.title       = element_text(color = INK,      size = 10),
    axis.text        = element_text(color = INK_SOFT, size = 8),
    axis.ticks       = element_line(color = INK_SOFT, linewidth = 0.3),
    axis.line        = element_line(color = INK_SOFT, linewidth = 0.4),
    plot.title       = element_text(color = INK, size = title_fs,
                                    margin = margin(b = 10)),
    plot.margin      = margin(12, 16, 12, 12)
  )

# Save (landscape: 3200x1800 via 8in x 4.5in at 400 dpi)
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)
