#' anyplot.ai
#' probability-weibull: Weibull Probability Plot for Reliability Analysis
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(scales)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"
GRID        <- alpha(INK, 0.15)

# Imprint palette: green (failures), lavender (suspended units), blue (fit)
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
TIME     <- "Time to failure (hours)"        # role: time_to_failure
PROB     <- "Cumulative failure probability" # role: cumulative_probability
CENSORED <- "Censored"                       # role: is_censored

# Data: turbine blade fatigue life, Weibull(shape = 2.3, scale = 8000); units still running at a
# staggered removal time are suspensions (right-censored).
# Replace this block with your own table, for example df <- read.csv("life.csv", check.names = FALSE)
set.seed(42)
n_total     <- 40
life        <- 8000 * (-log(runif(n_total)))^(1 / 2.3)
removal     <- runif(n_total, 4000, 14000)
times       <- pmin(life, removal)
is_censored <- life > removal
ord         <- order(times)
times       <- times[ord]
is_censored <- is_censored[ord]

# Johnson's adjusted ranks: each failure advances the rank by (n + 1 - previous) / (1 + units left);
# a suspension is plotted at Benard's median rank (rank - 0.3) / (n + 0.4) of the rank it has reached
adj_rank <- numeric(n_total)
prev     <- 0
for (i in seq_len(n_total)) {
  if (!is_censored[i]) prev <- prev + (n_total + 1 - prev) / (1 + n_total - i + 1)
  adj_rank[i] <- prev
}

df <- tibble::tibble(
  !!TIME     := times,
  !!PROB     := (adj_rank - 0.3) / (n_total + 0.4),
  !!CENSORED := is_censored
)

# Plot: reads only df and the constants above
weibull <- function(f) log(-log(1 - f))
# Plotting positions: the table's own, or Benard's median ranks when they are not probabilities
f_pos <- df[[PROB]]
if (any(f_pos <= 0 | f_pos >= 1, na.rm = TRUE)) {
  is_f  <- !df[[CENSORED]] %in% TRUE
  f_pos <- ifelse(is_f, (rank(ifelse(is_f, df[[TIME]], NA), na.last = "keep") - 0.3) / (nrow(df) + 0.4), NA)
  f_pos[!is_f] <- median(f_pos, na.rm = TRUE)
}
df$wb     <- weibull(f_pos)
df$status <- ifelse(df[[CENSORED]], "Censored (suspended)", "Failure")
fails     <- df[!df[[CENSORED]] %in% TRUE, ]

# Fit ln(-ln(1 - F)) = beta * ln(t) - beta * ln(eta) on the failures
fit      <- lm(wb ~ log_t, data = data.frame(wb = fails$wb, log_t = log(fails[[TIME]])))
beta_hat <- unname(coef(fit)[2])
eta_hat  <- unname(exp(-coef(fit)[1] / coef(fit)[2]))

x_seq   <- seq(log(min(fails[[TIME]], na.rm = TRUE) * 0.7), log(max(fails[[TIME]], na.rm = TRUE) * 1.3), length.out = 200)
df_line <- data.frame(t = exp(x_seq), wb = unname(coef(fit)[1] + coef(fit)[2] * x_seq))

# Probability ticks on the linearized axis, 63.2% = characteristic life
f_breaks  <- c(0.01, 0.05, 0.10, 0.20, 0.30, 0.50, 0.632, 0.80, 0.90, 0.95, 0.99)
wb_breaks <- weibull(f_breaks)
f_labels  <- paste0(formatC(f_breaks * 100, format = "g", digits = 3), "%")
y_lo      <- min(wb_breaks) - 0.3
ref_y     <- weibull(0.632)
x_min     <- min(df_line$t)

plot_title <- "probability-weibull · r · ggplot2 · anyplot.ai"
title_size <- max(8, round(12 * 67 / nchar(plot_title)))

p <- ggplot() +
  geom_line(data = df_line, aes(x = t, y = wb), color = IMPRINT_PALETTE[3], linewidth = 1.0) +
  annotate("segment", x = x_min, xend = eta_hat, y = ref_y, yend = ref_y,
           color = INK_MUTED, linewidth = 0.5, linetype = "dashed") +
  annotate("segment", x = eta_hat, xend = eta_hat, y = ref_y, yend = y_lo,
           color = INK_MUTED, linewidth = 0.5, linetype = "dashed") +
  geom_point(data = df,
             aes(x = .data[[TIME]], y = .data$wb, shape = .data$status, color = .data$status),
             size = 2.8, alpha = 0.85, stroke = 1.2) +
  annotate("label", x = min(fails[[TIME]], na.rm = TRUE) * 1.1, y = max(wb_breaks) - 0.2,
           label = sprintf("β (shape) = %.2f\nη (scale) = %.0f h", beta_hat, eta_hat),
           hjust = 0, vjust = 1, size = 3.5, color = INK_SOFT, fill = ELEVATED_BG,
           linewidth = 0.3, border.colour = INK_SOFT) +
  annotate("text", x = x_min * 1.3, y = ref_y + 0.17, label = "63.2%",
           hjust = 0, size = 2.5, color = INK_MUTED) +
  scale_x_log10(labels = label_comma()) +
  scale_y_continuous(breaks = wb_breaks, labels = f_labels,
                     limits = c(y_lo, max(wb_breaks) + 0.1)) +
  scale_color_manual(name = NULL, breaks = c("Failure", "Censored (suspended)"),
                     values = c("Failure" = IMPRINT_PALETTE[1], "Censored (suspended)" = IMPRINT_PALETTE[2])) +
  scale_shape_manual(name = NULL, breaks = c("Failure", "Censored (suspended)"), values = c("Failure" = 19, "Censored (suspended)" = 1)) +
  labs(title = plot_title, x = TIME, y = PROB) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major  = element_line(color = GRID, linewidth = 0.3),
    panel.grid.minor  = element_blank(),
    panel.border      = element_blank(),
    axis.line         = element_line(color = INK_SOFT, linewidth = 0.4),
    axis.title        = element_text(color = INK, size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    plot.title        = element_text(color = INK, size = title_size, face = "bold",
                                     margin = margin(b = 8)),
    legend.background = element_rect(fill = ELEVATED_BG, color = NA),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.position   = "bottom",
    legend.key        = element_rect(fill = NA, color = NA),
    plot.margin       = margin(12, 16, 12, 12)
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
