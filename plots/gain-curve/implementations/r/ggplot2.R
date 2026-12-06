#' anyplot.ai
#' gain-curve: Cumulative Gains Chart
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-09-05

library(ggplot2)
library(dplyr)
library(ragg)

# --- Theme tokens -----------------------------------------------------------
THEME    <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG  <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK      <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
GRID_COLOR <- scales::alpha(INK, 0.15)
ANYPLOT_NEUTRAL <- INK
# Imprint palette
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
Y_TRUE  <- "y_true"   # role: y_true
Y_SCORE <- "y_score"  # role: y_score

# Data: replace this block with your own table, for example df <- read.csv("churn.csv", check.names = FALSE)
# Churn-prevention scenario: a risk model scores customers by likelihood of
# churning; the gains curve shows how much of the actual churn base is
# captured as we contact increasing shares of the list, ranked by score.
set.seed(42)
n_customers <- 2000
churn_rate <- 0.18
true_risk <- rnorm(n_customers)
noise <- rnorm(n_customers, sd = 1.35)
churn_threshold <- quantile(true_risk, probs = 1 - churn_rate)
df <- tibble::tibble(
  !!Y_TRUE  := as.integer(true_risk >= churn_threshold),
  !!Y_SCORE := true_risk + noise
)

# Plot: reads only df and the constants above
CHURN_MODEL <- "Churn model"
RANDOM_TARGETING <- "Random targeting"

ranked <- df[order(df[[Y_SCORE]], decreasing = TRUE), ]
n_rows <- nrow(ranked)
gains <- tibble::tibble(
  pct_targeted = c(0, seq_len(n_rows) / n_rows * 100),
  pct_captured = c(0, cumsum(ranked[[Y_TRUE]]) / sum(ranked[[Y_TRUE]]) * 100),
  series = CHURN_MODEL
)
baseline <- tibble::tibble(
  pct_targeted = c(0, 100), pct_captured = c(0, 100),
  series = RANDOM_TARGETING
)
plot_df <- bind_rows(gains, baseline)

title_text <- "Churn Model · gain-curve · r · ggplot2 · anyplot.ai"

p <- ggplot(
  plot_df,
  aes(x = pct_targeted, y = pct_captured,
      color = series, linetype = series, linewidth = series)
) +
  geom_line() +
  scale_color_manual(values = setNames(c(IMPRINT_PALETTE[1], ANYPLOT_NEUTRAL),
                                       c(CHURN_MODEL, RANDOM_TARGETING))) +
  scale_linetype_manual(values = setNames(c("solid", "dashed"),
                                          c(CHURN_MODEL, RANDOM_TARGETING))) +
  scale_linewidth_manual(values = setNames(c(2.6, 1.5),
                                           c(CHURN_MODEL, RANDOM_TARGETING))) +
  scale_x_continuous(
    limits = c(0, 100), expand = expansion(mult = c(0, 0.02), add = c(0, 6)),
    labels = scales::label_number(suffix = "%")
  ) +
  scale_y_continuous(
    limits = c(0, 100), expand = expansion(mult = c(0, 0.02)),
    labels = scales::label_number(suffix = "%")
  ) +
  labs(
    title = title_text,
    x = "Percentage of Customers Targeted",
    y = "Percentage of Churners Captured"
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major  = element_line(color = GRID_COLOR, linewidth = 0.25),
    panel.grid.minor  = element_blank(),
    axis.title        = element_text(color = INK, size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    axis.ticks        = element_blank(),
    plot.title        = element_text(color = INK, size = 11),
    panel.border      = element_blank(),
    legend.title      = element_blank(),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.background = element_rect(fill = ELEVATED_BG, color = NA),
    legend.key.width  = grid::unit(1.6, "cm"),
    legend.position        = "inside",
    legend.position.inside = c(0.80, 0.18),
    plot.margin            = margin(t = 8, r = 22, b = 8, l = 8)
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
