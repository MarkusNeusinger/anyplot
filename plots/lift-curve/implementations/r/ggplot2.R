#' anyplot.ai
#' lift-curve: Model Lift Chart
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-09-05

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID_LINE   <- alpha(INK, 0.15)
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
DECILE_STEP <- 0.1                # decile markers every 10 % of the population
CALLOUT_AT  <- c(0.1, 0.5)        # deciles that carry a value callout

# Columns: set these to your table's column names
Y_TRUE  <- "Actual fraud (0/1)"   # role: y_true
Y_SCORE <- "Model fraud score"    # role: y_score

# Data: replace this block with your own table, for example df <- read.csv("scores.csv", check.names = FALSE)
set.seed(42)
n_transactions <- 4000
is_fraud <- rbinom(n_transactions, 1, 0.06)
fraud_score <- rbeta(n_transactions, 6, 2)
legit_score <- rbeta(n_transactions, 2, 6)
df <- tibble::tibble(
  !!Y_TRUE  := is_fraud,
  !!Y_SCORE := ifelse(is_fraud == 1, fraud_score, legit_score)
)

# Plot: reads only df and the constants above
transactions <- df %>%
  arrange(desc(.data[[Y_SCORE]])) %>%
  mutate(
    rank = row_number(),
    pct_targeted = rank / n() * 100,
    lift = (cumsum(.data[[Y_TRUE]]) / rank) / mean(.data[[Y_TRUE]])
  )

decile_marks <- transactions %>%
  filter(rank %in% round(n() * seq(DECILE_STEP, 1.0, by = DECILE_STEP)))

callouts <- decile_marks %>%
  filter(rank %in% round(nrow(transactions) * CALLOUT_AT)) %>%
  mutate(label = sprintf("%.1fx @ %d%%", lift, round(pct_targeted)))

label_gap <- max(transactions$lift, na.rm = TRUE) * 0.06

p <- ggplot(transactions, aes(x = pct_targeted, y = lift)) +
  geom_hline(aes(yintercept = 1, color = "Random baseline"),
             linetype = "dashed", linewidth = 0.8) +
  geom_line(aes(color = "Model"), linewidth = 1.2) +
  geom_point(data = decile_marks, color = IMPRINT_PALETTE[1], size = 3) +
  annotate(
    "text",
    x = callouts$pct_targeted, y = callouts$lift + label_gap, label = callouts$label,
    color = INK, size = 3.2, fontface = "bold", hjust = 0
  ) +
  scale_color_manual(
    name   = NULL,
    values = c("Model" = IMPRINT_PALETTE[1], "Random baseline" = INK_SOFT)
  ) +
  scale_x_continuous(labels = scales::label_percent(scale = 1)) +
  labs(
    title = "Fraud Detection Model · lift-curve · r · ggplot2 · anyplot.ai",
    x = "Population Targeted",
    y = "Cumulative Lift"
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.y = element_line(color = GRID_LINE, linewidth = 0.3),
    panel.grid.major.x = element_blank(),
    panel.grid.minor  = element_blank(),
    axis.title        = element_text(color = INK,      size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    axis.ticks        = element_blank(),
    plot.title        = element_text(color = INK,      size = 12),
    legend.position   = "inside",
    legend.position.inside = c(0.98, 0.94),
    legend.justification = c(1, 1),
    legend.background = element_rect(fill = ELEVATED_BG, color = INK_SOFT, linewidth = 0.3),
    legend.margin     = margin(t = 8, r = 8, b = 8, l = 8),
    legend.key        = element_blank(),
    legend.text       = element_text(color = INK_SOFT, size = 8)
  )

# --- Save ---------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)
