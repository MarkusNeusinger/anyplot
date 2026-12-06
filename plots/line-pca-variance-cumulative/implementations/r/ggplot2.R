#' anyplot.ai
#' line-pca-variance-cumulative: Cumulative Explained Variance for PCA Component Selection
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(ragg)

# --- Theme tokens -----------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"

# Imprint palette
IMPRINT_PALETTE <- c(
  "#009E73", "#C475FD", "#4467A3", "#BD8233",
  "#AE3030", "#2ABCCD", "#954477", "#99B314"
)

# Bars sit behind the curve; the dark page needs more opacity to keep them visible
BAR_ALPHA <- if (THEME == "light") 0.13 else 0.28

# Reference thresholds (percent of variance) the spec asks for
THRESHOLDS <- c(90, 95)

# Columns: set these to your table's column names
COMPONENT  <- "Number of Principal Components"  # role: n_components
INDIVIDUAL <- "Individual Explained Variance"   # role: explained_variance_ratio
CUMULATIVE <- "Cumulative Explained Variance"   # role: extra

# Data: replace this block with your own table, for example df <- read.csv("pca.csv", check.names = FALSE)
# 300-sample x 15-feature sensor dataset driven by 3 latent factors,
# giving a PCA scree with a steep rise over the first three components
set.seed(42)
n_obs      <- 300
n_features <- 15

f1 <- rnorm(n_obs)
f2 <- rnorm(n_obs)
f3 <- rnorm(n_obs)

X <- matrix(0, nrow = n_obs, ncol = n_features)
for (i in 1:5)   X[, i] <- f1 * (1.8 - 0.25 * i) + rnorm(n_obs, 0, 0.3)
for (i in 6:10)  X[, i] <- f2 * (1.3 - 0.12 * (i - 5)) + rnorm(n_obs, 0, 0.4)
for (i in 11:15) X[, i] <- f3 * (0.9 - 0.08 * (i - 10)) + rnorm(n_obs, 0, 0.5)

pca     <- prcomp(X, center = TRUE, scale. = TRUE)
var_ind <- pca$sdev^2 / sum(pca$sdev^2) * 100

df <- tibble::tibble(
  !!COMPONENT  := seq_along(var_ind),
  !!INDIVIDUAL := var_ind,
  !!CUMULATIVE := cumsum(var_ind)
)

# Plot: reads only df and the constants above
n_comp  <- nrow(df)
var_cum <- df[[CUMULATIVE]]

thr90 <- min(which(var_cum >= THRESHOLDS[1]))

# Elbow: point of maximum distance from the line joining first and last values
x_all     <- df[[COMPONENT]]
a_coef    <- var_cum[n_comp] - var_cum[1]
b_coef    <- -(x_all[n_comp] - x_all[1])
c_coef    <- -a_coef * x_all[1] - b_coef * var_cum[1]
knee_dist <- abs(a_coef * x_all + b_coef * var_cum + c_coef) / sqrt(a_coef^2 + b_coef^2)
elbow_pc  <- which.max(knee_dist)
elbow_df  <- df[elbow_pc, ]

y_top <- max(var_cum) * 1.05

title_str <- "line-pca-variance-cumulative · r · ggplot2 · anyplot.ai"

p <- ggplot(df, aes(x = .data[[COMPONENT]])) +
  geom_col(aes(y = .data[[INDIVIDUAL]]),
           fill = IMPRINT_PALETTE[1], alpha = BAR_ALPHA, width = 0.65) +
  geom_hline(yintercept = THRESHOLDS, linetype = "dashed",
             color = INK_SOFT, linewidth = 0.55) +
  geom_vline(xintercept = elbow_df[[COMPONENT]], linetype = "dotted",
             color = IMPRINT_PALETTE[1], linewidth = 0.65, alpha = 0.55) +
  geom_line(aes(y = .data[[CUMULATIVE]]),
            color = IMPRINT_PALETTE[1], linewidth = 1.2) +
  geom_point(aes(y = .data[[CUMULATIVE]]),
             color = IMPRINT_PALETTE[1], size = 2.8) +
  # 95% label sits above its line, 90% label below its line, so neither touches a line
  annotate("text", x = min(x_all) + 0.2, y = THRESHOLDS[2] + 0.5,
           label = sprintf("%d%%", THRESHOLDS[2]),
           color = INK_MUTED, size = 3.2, hjust = 0, vjust = 0) +
  annotate("text", x = min(x_all) + 0.2, y = THRESHOLDS[1] - 0.5,
           label = sprintf("%d%%", THRESHOLDS[1]),
           color = INK_MUTED, size = 3.2, hjust = 0, vjust = 1) +
  annotate("text", x = x_all[thr90] + 0.3, y = THRESHOLDS[1] - 4,
           label = sprintf("PC%d\n%d%%", x_all[thr90], THRESHOLDS[1]),
           color = INK_MUTED, size = 3.2, hjust = 0, vjust = 1, lineheight = 0.9) +
  geom_point(data = elbow_df, aes(y = .data[[CUMULATIVE]]),
             shape = 21, size = 5.5, stroke = 1.3,
             color = IMPRINT_PALETTE[1], fill = PAGE_BG) +
  annotate("text", x = elbow_df[[COMPONENT]] + 0.3, y = elbow_df[[CUMULATIVE]] - 3,
           label = sprintf("PC%d elbow", elbow_df[[COMPONENT]]),
           color = IMPRINT_PALETTE[1], size = 3.2, hjust = 0, vjust = 1) +
  annotate("text", x = median(x_all), y = y_top * 0.085, label = "Bars: individual variance per component",
           color = INK_SOFT, size = 3.2, hjust = 0.5) +
  scale_x_continuous(breaks = x_all) +
  scale_y_continuous(
    limits = c(0, y_top),
    breaks = seq(0, 100, 20),
    labels = function(x) paste0(x, "%")
  ) +
  labs(
    x     = COMPONENT,
    y     = CUMULATIVE,
    title = title_str
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.y = element_line(color = alpha(INK, 0.15), linewidth = 0.3),
    panel.grid.major.x = element_blank(),
    panel.grid.minor   = element_blank(),
    panel.border       = element_blank(),
    axis.line          = element_line(color = INK_SOFT, linewidth = 0.45),
    axis.ticks         = element_blank(),
    axis.title         = element_text(color = INK, size = 10),
    axis.text          = element_text(color = INK_SOFT, size = 8),
    plot.title         = element_text(color = INK, size = 12, face = "bold",
                                      margin = margin(b = 14)),
    plot.margin        = margin(22, 24, 18, 18)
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
