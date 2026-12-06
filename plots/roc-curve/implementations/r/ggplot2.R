#' anyplot.ai
#' roc-curve: ROC Curve with AUC
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-09-05

library(ggplot2)
library(dplyr)
library(ragg)
library(scales)

# --- Theme tokens -------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Threshold sweep: one (fpr, tpr) point per distinct score, highest threshold first.
roc_points <- function(scores, labels) {
  thresholds <- sort(unique(c(scores, Inf, -Inf)), decreasing = TRUE)
  n_pos <- sum(labels == 1)
  n_neg <- sum(labels == 0)
  tpr <- sapply(thresholds, function(t) sum(scores >= t & labels == 1) / n_pos)
  fpr <- sapply(thresholds, function(t) sum(scores >= t & labels == 0) / n_neg)
  tibble::tibble(fpr = fpr, tpr = tpr)
}

# Columns: set these to your table's column names
MODEL <- "Model"                   # role: extra
FPR   <- "False Positive Rate"     # role: fpr
TPR   <- "True Positive Rate"      # role: tpr
AUC   <- "AUC"                     # role: auc

# Data: replace this block with your own table, for example df <- read.csv("roc.csv", check.names = FALSE)
set.seed(42)
# Diagnostic test scores for two candidate classifiers separating
# disease-positive from disease-negative patients.
n_patients <- 400
disease <- rbinom(n_patients, 1, 0.4)

score_logistic <- ifelse(disease == 1,
                          rnorm(n_patients, mean = 2.2, sd = 1.0),
                          rnorm(n_patients, mean = 0.0, sd = 1.0))
score_forest <- ifelse(disease == 1,
                        rnorm(n_patients, mean = 1.2, sd = 1.1),
                        rnorm(n_patients, mean = 0.0, sd = 1.1))

model_names <- c("Logistic Regression", "Random Forest")

df <- bind_rows(
  roc_points(score_logistic, disease) %>% mutate(model = model_names[1]),
  roc_points(score_forest, disease) %>% mutate(model = model_names[2])
) %>%
  rename(!!MODEL := model, !!FPR := fpr, !!TPR := tpr) %>%
  group_by(.data[[MODEL]]) %>%
  # Trapezoidal-rule AUC per model (fpr is monotonic non-decreasing within each model).
  mutate(!!AUC := sum(diff(.data[[FPR]]) * (head(.data[[TPR]], -1) + tail(.data[[TPR]], -1)) / 2)) %>%
  ungroup()

# Plot: reads only df and the constants above
df <- df %>% mutate(across(all_of(MODEL), \(v) factor(v, levels = unique(v))))

# Legend entries carry each model's AUC (the first row's value per model).
legend_labels <- df %>%
  group_by(.data[[MODEL]]) %>%
  summarise(label = sprintf("%s (AUC = %.2f)", first(.data[[MODEL]]), first(.data[[AUC]])), .groups = "drop")

# Youden's J optimal threshold on the first (strongest) model, for the focal marker.
optimal_point <- df %>%
  filter(.data[[MODEL]] == first(.data[[MODEL]])) %>%
  mutate(youden = .data[[TPR]] - .data[[FPR]]) %>%
  slice_max(youden, n = 1, with_ties = FALSE)

p <- ggplot(df, aes(x = .data[[FPR]], y = .data[[TPR]], color = .data[[MODEL]])) +
  geom_abline(intercept = 0, slope = 1, linetype = "dashed",
              linewidth = 0.6, color = INK_SOFT) +
  geom_line(linewidth = 1.2) +
  geom_point(data = optimal_point, aes(x = .data[[FPR]], y = .data[[TPR]]),
             shape = 21, size = 3, stroke = 1.2,
             color = IMPRINT_PALETTE[1], fill = PAGE_BG, inherit.aes = FALSE) +
  annotate("text", x = pmin(optimal_point[[FPR]] + 0.03, 0.97),
           y = optimal_point[[TPR]] - 0.05, label = "Optimal threshold",
           hjust = 0, size = 3.5, color = INK_SOFT) +
  annotate("text", x = 0.98 * max(df[[FPR]]), y = 0.90 * max(df[[TPR]]),
           label = "Random classifier",
           hjust = 1, size = 3.5, color = INK_SOFT, angle = 41) +
  scale_color_manual(values = rep_len(IMPRINT_PALETTE, nlevels(df[[MODEL]])), labels = legend_labels$label) +
  scale_x_continuous(limits = c(0, 1), breaks = seq(0, 1, 0.25),
                      expand = expansion(mult = c(0.01, 0.03))) +
  scale_y_continuous(limits = c(0, 1), breaks = seq(0, 1, 0.25),
                      expand = expansion(mult = c(0.01, 0.03))) +
  coord_fixed(ratio = 1) +
  labs(
    title = "Disease Diagnostic Test · roc-curve · r · ggplot2 · anyplot.ai",
    x = FPR,
    y = TPR,
    color = NULL
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background       = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background      = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.y    = element_line(color = alpha(INK, 0.15), linewidth = 0.5),
    panel.grid.major.x    = element_blank(),
    panel.grid.minor      = element_blank(),
    axis.title            = element_text(color = INK, size = 10),
    axis.text              = element_text(color = INK_SOFT, size = 8),
    axis.line              = element_line(color = INK_SOFT),
    plot.title              = element_text(color = INK, size = 12),
    legend.position        = "inside",
    legend.position.inside = c(0.68, 0.14),
    legend.background      = element_rect(fill = ELEVATED_BG, color = NA),
    legend.text            = element_text(color = INK_SOFT, size = 8),
    legend.title            = element_blank()
  )

# --- Save -------------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)
