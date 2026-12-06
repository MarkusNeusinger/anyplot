#' anyplot.ai
#' volcano-basic: Volcano Plot for Statistical Significance
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-09-09

library(ggplot2)
library(dplyr)
library(ragg)
library(scales)

# --- Theme tokens -----------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"
GRID        <- alpha(INK, 0.15)
IMPRINT_UP   <- "#AE3030"  # Imprint semantic anchor for bad/loss/error — up-regulated
IMPRINT_DOWN <- "#4467A3"  # Imprint blue — down-regulated
IMPRINT_NS   <- INK_MUTED  # Imprint muted anchor — not significant

# --- Constants --------------------------------------------------------------
FC_CUTOFF  <- 1              # 2-fold change on the log2 scale
P_CUTOFF   <- 0.05           # significance level
N_LABELS   <- 3              # top hits labeled per direction
NOT_SIG    <- "Not significant"  # status class that stays gray and unlabeled

# Columns: set these to your table's column names
GENE   <- "Gene"                # role: label
LOG2FC <- "Log2 Fold Change"    # role: log2_fold_change
NLP    <- "-Log10 (p-value)"    # role: neg_log10_pvalue
STATUS <- "Status"              # role: significant

# Data
# Simulated differential gene expression results (RNA-seq treatment vs control).
# Replace this block with your own table, for example df <- read.csv("results.csv", check.names = FALSE)
set.seed(42)
n_genes <- 2400

log2_fold_change <- c(
  rnorm(n_genes * 0.88, mean = 0, sd = 0.6),
  rnorm(n_genes * 0.06, mean = 2.4, sd = 0.9),
  rnorm(n_genes * 0.06, mean = -2.4, sd = 0.9)
)
neg_log10_pvalue <- pmax(
  0,
  0.55 * abs(log2_fold_change) + rgamma(length(log2_fold_change), shape = 1.6, rate = 1.4)
)

df <- tibble::tibble(
  !!GENE   := paste0("GENE", seq_along(log2_fold_change)),
  !!LOG2FC := log2_fold_change,
  !!NLP    := neg_log10_pvalue
) %>%
  mutate(
    !!STATUS := factor(
      case_when(
        .data[[NLP]] >= -log10(P_CUTOFF) & .data[[LOG2FC]] >= FC_CUTOFF  ~ "Up-regulated",
        .data[[NLP]] >= -log10(P_CUTOFF) & .data[[LOG2FC]] <= -FC_CUTOFF ~ "Down-regulated",
        TRUE                                                             ~ NOT_SIG
      ),
      levels = c(NOT_SIG, "Up-regulated", "Down-regulated")
    )
  )

# Plot
title_text <- "volcano-basic · r · ggplot2 · anyplot.ai"
sig_line   <- -log10(P_CUTOFF)

# ggrepel is not installed in the CI R environment (see .github/actions/setup-r),
# so the top-hit gene labels use a manual rank-based x/y nudge fan-out
# instead of geom_text_repel() collision avoidance.
top_labels <- df %>%
  filter(.data[[STATUS]] != NOT_SIG) %>%
  group_by(.data[[STATUS]]) %>%
  slice_max(order_by = .data[[NLP]], n = N_LABELS) %>%
  arrange(.data[[STATUS]], desc(.data[[NLP]])) %>%
  mutate(
    rank_in_group = row_number(),
    label_x = .data[[LOG2FC]] + if_else(.data[[LOG2FC]] > 0, 0.35, -0.35),
    label_y = .data[[NLP]] + 0.7 * rank_in_group
  ) %>%
  ungroup()

p <- ggplot(df, aes(x = .data[[LOG2FC]], y = .data[[NLP]], color = .data[[STATUS]])) +
  geom_vline(xintercept = c(-FC_CUTOFF, FC_CUTOFF), color = INK_SOFT,
             linewidth = 0.4, linetype = "dashed") +
  geom_hline(yintercept = sig_line, color = INK_SOFT,
             linewidth = 0.4, linetype = "dashed") +
  geom_point(data = filter(df, .data[[STATUS]] == NOT_SIG),
             size = 1.0, alpha = 0.22) +
  geom_point(data = filter(df, .data[[STATUS]] != NOT_SIG),
             size = 2.2, alpha = 0.8) +
  geom_text(
    data = top_labels,
    aes(label = .data[[GENE]], x = label_x, y = label_y),
    hjust = 0.5,
    vjust = 0,
    size = 2.6,
    fontface = "italic",
    show.legend = FALSE
  ) +
  scale_color_manual(
    values = rep_len(c(IMPRINT_NS, IMPRINT_UP, IMPRINT_DOWN), n_distinct(df[[STATUS]]))
  ) +
  labs(title = title_text, x = LOG2FC, y = NLP, color = STATUS) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major  = element_line(color = GRID, linewidth = 0.3),
    panel.grid.minor  = element_blank(),
    axis.title        = element_text(color = INK, size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    axis.ticks        = element_blank(),
    axis.line         = element_line(color = INK_SOFT, linewidth = 0.3),
    plot.title        = element_text(color = INK, size = 12),
    legend.position   = "top",
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.title      = element_text(color = INK, size = 10),
    legend.background = element_blank(),
    legend.key        = element_blank()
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
