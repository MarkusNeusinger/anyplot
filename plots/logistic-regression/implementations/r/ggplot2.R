#' anyplot.ai
#' logistic-regression: Logistic Regression Curve Plot
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-07

library(ggplot2)
library(ragg)

# --- Theme tokens -----------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint palette
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# --- Columns: set these to your table's column names ------------------------
BIOMARKER <- "Serum CRP (mg/L)"  # role: x
STATUS    <- "Status"           # role: y
PROB      <- "Probability"      # role: probability
CI_LOWER  <- "CI lower"         # role: ci_lower
CI_UPPER  <- "CI upper"         # role: ci_upper

# Data: replace this block with your own table, for example df <- read.csv("patients.csv", check.names = FALSE)
# Medical diagnostic context: serum CRP (strictly positive, right-skewed) predicts disease probability
set.seed(42)
n <- 150
biomarker <- rlnorm(n, meanlog = log(5), sdlog = 0.45)
disease <- rbinom(n, size = 1, prob = plogis(0.8 * (biomarker - 5)))
df <- tibble::tibble(
  !!BIOMARKER := biomarker,
  !!STATUS    := factor(disease, levels = c(0, 1), labels = c("No Disease", "Disease"))
)

# Plot: reads only df and the constants above
status_fct <- as.factor(df[[STATUS]])  # keeps the level order of a factor
status_num <- as.integer(as.integer(status_fct) > 1L)  # first level = 0, any other = 1
fit <- glm(y ~ x, family = binomial(link = "logit"),
           data = data.frame(x = df[[BIOMARKER]], y = status_num))

# Smooth curve with a 95% interval built on the link scale (stays within 0..1)
x_range <- range(df[[BIOMARKER]], na.rm = TRUE)
curve <- data.frame(x = seq(x_range[1] - 0.5, x_range[2] + 0.5, length.out = 300))
pred <- predict(fit, newdata = curve, type = "link", se.fit = TRUE)
curve[[PROB]]     <- plogis(pred$fit)
curve[[CI_LOWER]] <- plogis(pred$fit - 1.96 * pred$se.fit)
curve[[CI_UPPER]] <- plogis(pred$fit + 1.96 * pred$se.fit)

# Jitter along y only, so every point keeps its exact x value
points_df <- data.frame(
  x      = df[[BIOMARKER]],
  status = status_fct
)
points_df$y <- status_num + rnorm(nrow(df), sd = 0.03)

p <- ggplot() +
  geom_ribbon(data = curve, aes(x = x, ymin = .data[[CI_LOWER]], ymax = .data[[CI_UPPER]]),
              fill = INK_SOFT, alpha = 0.18) +
  geom_hline(yintercept = 0.5, linetype = "dashed", color = INK_SOFT,
             linewidth = 0.5) +
  annotate("text", x = max(curve$x), y = 0.5, label = "Decision threshold (0.5)",
           hjust = 1, vjust = -0.6, color = INK_SOFT, size = 3.2) +
  geom_point(data = points_df, aes(x = x, y = y, color = status),
             size = 2.5, alpha = 0.6) +
  geom_line(data = curve, aes(x = x, y = .data[[PROB]]),
            color = INK, linewidth = 1.2) +
  scale_color_manual(values = rep_len(IMPRINT_PALETTE, nlevels(status_fct))) +
  scale_y_continuous(limits = c(-0.1, 1.1), breaks = seq(0, 1, 0.25)) +
  labs(
    title = "logistic-regression · r · ggplot2 · anyplot.ai",
    x = BIOMARKER,
    y = PROB,
    color = STATUS
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major  = element_line(color = alpha(INK, 0.15), linewidth = 0.3),
    panel.grid.minor  = element_line(color = alpha(INK, 0.05), linewidth = 0.2),
    panel.border      = element_blank(),
    axis.title        = element_text(color = INK, size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    axis.line         = element_line(color = INK_SOFT, linewidth = 0.3),
    plot.title        = element_text(color = INK, size = 12),
    legend.background = element_rect(fill = ELEVATED_BG, color = NA),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.title      = element_text(color = INK, size = 10),
    legend.position   = "inside",
    legend.position.inside = c(0.12, 0.62)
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
