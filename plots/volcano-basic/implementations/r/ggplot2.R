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
IMPRINT_UP   <- "#AE3030"  # Imprint semantic anchor for bad/loss/error — up-regulated
IMPRINT_DOWN <- "#4467A3"  # Imprint blue — down-regulated
IMPRINT_NS   <- INK_MUTED  # Imprint muted anchor — not significant

# --- Constants --------------------------------------------------------------
FC_CUTOFF  <- 1              # 2-fold change on the log2 scale
P_CUTOFF   <- 0.05           # significance threshold on the raw p-value
N_LABELLED <- 3              # top hits named per direction

# Columns: set these to your table's column names
LOG2FC  <- "Log2 Fold Change"   # role: log2_fold_change
NEGLOGP <- "-Log10 (p-value)"   # role: neg_log10_pvalue
GENE    <- "Gene"               # role: label

# Data: replace this block with your own table, for example df <- read.csv("de_results.csv", check.names = FALSE)
set.seed(42)
n_genes <- 2400
fold_change <- c(
  rnorm(n_genes * 0.88, mean = 0, sd = 0.6),
  rnorm(n_genes * 0.06, mean = 2.4, sd = 0.9),
  rnorm(n_genes * 0.06, mean = -2.4, sd = 0.9)
)
neg_log_p <- pmax(
  0,
  0.55 * abs(fold_change) + rgamma(length(fold_change), shape = 1.6, rate = 1.4)
)
# Gene symbols in the style of HGNC: 60 family prefixes x 40 members, all distinct
prefixes <- c(
  "CDK", "MAPK", "IL", "TNF", "STAT", "SOX", "FOXO", "HOX", "KRT", "COL",
  "MMP", "CXCL", "CCL", "IFIT", "ISG", "SLC", "ABC", "CYP", "GST", "HSP",
  "BCL", "CASP", "TP", "MYC", "JUN", "FOS", "EGR", "NFK", "RAB", "RHO",
  "PIK", "AKT", "SMAD", "WNT", "FGF", "VEGF", "TGF", "BMP", "NOTCH", "HES",
  "LAMB", "ITG", "CDH", "MUC", "APO", "LDL", "PPAR", "SREBF", "FASN", "ACAC",
  "GATA", "PAX", "KLF", "ZNF", "DUSP", "SERP", "TIMP", "LGALS", "CD", "HLA"
)
symbols <- with(expand.grid(prefix = prefixes, member = 1:40, stringsAsFactors = FALSE),
                paste0(prefix, member))
df <- tibble::tibble(
  !!GENE    := sample(symbols, length(fold_change)),
  !!LOG2FC  := fold_change,
  !!NEGLOGP := neg_log_p
)

# Plot: reads only df and the constants above
title_text <- "volcano-basic · r · ggplot2 · anyplot.ai"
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

# ggrepel is not installed in the CI R environment (see .github/actions/setup-r),
# so the top-hit gene labels use a manual rank-based x/y nudge fan-out instead of
# geom_text_repel() collision avoidance. Only the labels move, never the points.
top_labels <- df %>%
  filter(status != "Not significant") %>%
  group_by(status) %>%
  slice_max(order_by = .data[[NEGLOGP]], n = N_LABELLED) %>%
  arrange(status, desc(.data[[NEGLOGP]])) %>%
  mutate(
    rank_in_group = row_number(),
    label_x = .data[[LOG2FC]] + if_else(.data[[LOG2FC]] > 0, 0.35, -0.35),
    label_y = .data[[NEGLOGP]] + 0.7 * rank_in_group
  ) %>%
  ungroup()

p <- ggplot(df, aes(x = .data[[LOG2FC]], y = .data[[NEGLOGP]], color = status)) +
  geom_vline(xintercept = c(-FC_CUTOFF, FC_CUTOFF), color = INK_SOFT,
             linewidth = 0.4, linetype = "dashed") +
  geom_hline(yintercept = sig_cutoff, color = INK_SOFT,
             linewidth = 0.4, linetype = "dashed") +
  geom_point(data = filter(df, status == "Not significant"),
             size = 1.0, alpha = 0.22) +
  geom_point(data = filter(df, status != "Not significant"),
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
  annotate("text", x = Inf, y = sig_cutoff, label = paste0("p = ", P_CUTOFF),
           hjust = 1.1, vjust = -0.6, size = 2.6, color = INK_SOFT) +
  annotate("text", x = -FC_CUTOFF, y = -Inf, label = "2-fold down",
           hjust = 1.08, vjust = -0.8, size = 2.6, color = INK_SOFT) +
  annotate("text", x = FC_CUTOFF, y = -Inf, label = "2-fold up",
           hjust = -0.08, vjust = -0.8, size = 2.6, color = INK_SOFT) +
  scale_color_manual(
    values = c(
      "Not significant" = IMPRINT_NS,
      "Up-regulated"     = IMPRINT_UP,
      "Down-regulated"   = IMPRINT_DOWN
    ),
    name = "Status"
  ) +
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
