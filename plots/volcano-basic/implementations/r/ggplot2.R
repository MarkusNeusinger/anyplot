#' anyplot.ai
#' volcano-basic: Volcano Plot for Statistical Significance
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-26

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
IMPRINT_UP   <- "#AE3030"  # Imprint semantic anchor for bad/loss/error — up-regulated
IMPRINT_DOWN <- "#4467A3"  # Imprint blue — down-regulated
IMPRINT_NS   <- INK_MUTED  # Imprint muted anchor — not significant

# --- Constants --------------------------------------------------------------
FC_CUTOFF  <- 1              # 2-fold change on the log2 scale
P_CUTOFF   <- 0.05           # significance threshold on the raw p-value
N_LABELLED <- 3              # top hits named per direction

# Columns: set these to your table's column names
LOG2FC  <- "Log2 Fold Change (foragers vs. nurses)"   # role: log2_fold_change
NEGLOGP <- "-Log10 (p-value)"                          # role: neg_log10_pvalue
GENE    <- "Gene"                                      # role: label

# Data: replace this block with your own table, for example df <- read.csv("de_results.csv", check.names = FALSE)
# An invented honeybee experiment: forager vs. nurse brains, 9,000 genes
set.seed(42)
n_genes <- 9000
is_regulated <- runif(n_genes) < 0.085
effect <- ifelse(
  is_regulated,
  ifelse(runif(n_genes) < 0.6, 1, -1) * (0.5 + rgamma(n_genes, shape = 2.5, rate = 4.0)),
  0
)
fold_change <- rnorm(n_genes, mean = 0, sd = 0.4) + effect
std_error <- exp(rnorm(n_genes, mean = log(0.72), sd = 0.4))
# Two-sided raw p-value from the z statistic, kept on the log scale for tiny values
neg_log_p <- pmax(
  0,
  -(pnorm(-abs(fold_change / std_error), log.p = TRUE) + log(2)) / log(10)
)
df <- tibble::tibble(
  !!GENE    := sprintf("HB_%04d", sample(n_genes)),
  !!LOG2FC  := fold_change,
  !!NEGLOGP := neg_log_p
)

# Plot: reads only df and the constants above
title_text <- "Genes in the Honeybee Brain · volcano-basic · r · ggplot2 · anyplot.ai"
sig_cutoff <- -log10(P_CUTOFF)

df <- df %>%
  mutate(
    status = case_when(
      .data[[NEGLOGP]] >= sig_cutoff & .data[[LOG2FC]] >= FC_CUTOFF  ~ "Up-regulated",
      .data[[NEGLOGP]] >= sig_cutoff & .data[[LOG2FC]] <= -FC_CUTOFF ~ "Down-regulated",
      TRUE                                                           ~ "Not significant"
    ),
    status = factor(status, levels = c("Not significant", "Up-regulated", "Down-regulated"))
  )

# Names of the strongest hits per direction, set beside their own point
# (up: to the right, down: to the left); only the labels are offset, never the points.
top_labels <- df %>%
  filter(status != "Not significant") %>%
  group_by(status) %>%
  slice_max(order_by = .data[[NEGLOGP]], n = N_LABELLED) %>%
  arrange(status, desc(.data[[NEGLOGP]])) %>%
  mutate(
    # a hit whose next lower neighbour is within half a unit gets its name on the inner side
    crowded = !is.na(lead(.data[[NEGLOGP]])) & (.data[[NEGLOGP]] - lead(.data[[NEGLOGP]])) < 0.5
  ) %>%
  ungroup() %>%
  mutate(
    side    = if_else(.data[[LOG2FC]] > 0, 1, -1) * if_else(crowded, -1, 1),
    label_x = .data[[LOG2FC]] + side * 0.12
  )

p <- ggplot(df, aes(x = .data[[LOG2FC]], y = .data[[NEGLOGP]], color = status)) +
  geom_point(data = filter(df, status == "Not significant"),
             size = 1.0, alpha = 0.22, stroke = 0) +
  geom_point(data = filter(df, status != "Not significant"),
             size = 2.2, alpha = 0.8, stroke = 0) +
  geom_vline(xintercept = c(-FC_CUTOFF, FC_CUTOFF), color = INK_SOFT,
             linewidth = 0.4, linetype = "dashed") +
  geom_hline(yintercept = sig_cutoff, color = INK_SOFT,
             linewidth = 0.4, linetype = "dashed") +
  geom_text(
    data = top_labels,
    aes(label = .data[[GENE]], x = label_x, y = .data[[NEGLOGP]], hjust = if_else(side > 0, 0, 1)),
    color = INK,
    vjust = 0.5,
    size = 2.8,
    show.legend = FALSE
  ) +
  annotate("text", x = Inf, y = sig_cutoff, label = paste0("p = ", P_CUTOFF),
           hjust = 1.1, vjust = -0.6, size = 2.6, color = INK_SOFT) +
  annotate("text", x = -FC_CUTOFF, y = -Inf, label = "2-fold down",
           hjust = 1.08, vjust = -0.8, size = 2.6, color = INK_SOFT) +
  annotate("text", x = FC_CUTOFF, y = -Inf, label = "2-fold up",
           hjust = -0.08, vjust = -0.8, size = 2.6, color = INK_SOFT) +
  scale_x_continuous(expand = expansion(add = 0.9)) +
  scale_color_manual(
    values = c(
      "Not significant" = IMPRINT_NS,
      "Up-regulated"     = IMPRINT_UP,
      "Down-regulated"   = IMPRINT_DOWN
    ),
    name = "Status"
  ) +
  guides(color = guide_legend(override.aes = list(size = 2.5, alpha = 1))) +
  labs(
    title = title_text,
    x = LOG2FC,
    y = expression(-Log[10] * " (p-value)")
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major  = element_line(color = alpha(INK, 0.15), linewidth = 0.3),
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
