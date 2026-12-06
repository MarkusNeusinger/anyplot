#' anyplot.ai
#' ma-differential-expression: MA Plot for Differential Expression
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens (Imprint palette — see prompts/default-style-guide.md)
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"
GRID        <- alpha(INK, 0.15)  # INK at 15 %, the style guide's grid tone
GRID_MINOR  <- alpha(INK, 0.05)

IMPRINT_PALETTE <- c(
  "#009E73",  # 1 — brand green (always first series)
  "#C475FD",  # 2 — lavender
  "#4467A3",  # 3 — blue
  "#BD8233",  # 4 — ochre
  "#AE3030",  # 5 — matte red
  "#2ABCCD",  # 6 — cyan
  "#954477",  # 7 — rose
  "#99B314"   # 8 — lime
)

# Columns: set these to your table's column names
MEAN_EXPR   <- "Mean Average Expression (log₂)"  # role: mean_expression
LOG_FC      <- "Log₂ Fold Change"                 # role: log_fold_change
SIGNIFICANT <- "Significant"                      # role: significant
GENE        <- "Gene"                             # role: gene_name

# Data: replace this block with your own table, for example df <- read.csv("deseq2_results.csv", check.names = FALSE)
set.seed(42)
n_genes   <- 12000
mean_expr <- 0.5 + 17 * rbeta(n_genes, shape1 = 1.8, shape2 = 4)  # log2 mean expression, 0.5-17.5
lfc       <- rnorm(n_genes, mean = -0.08 * exp(-mean_expr / 4), sd = 0.3)
n_sig     <- round(n_genes * 0.07)
sig_idx   <- sample(n_genes, n_sig)
lfc[sig_idx] <- lfc[sig_idx] + rnorm(n_sig, mean = 0, sd = 2.8)
is_sig    <- seq_len(n_genes) %in% sig_idx
df <- tibble::tibble(
  !!MEAN_EXPR   := mean_expr,
  !!LOG_FC      := lfc,
  !!SIGNIFICANT := is_sig,
  !!GENE        := NA_character_
)
top_idx <- which(is_sig)[order(abs(lfc[is_sig]), decreasing = TRUE)][1:10]
df[[GENE]][top_idx] <- c("MYC", "TNF", "TP53", "IL6", "VEGFA",
                         "EGFR", "BRCA1", "CD8A", "FOXP3", "HIF1A")

# Plot: reads only df and the constants above
NON_SIGNIFICANT <- paste0("Non-", tolower(SIGNIFICANT))  # legend key of the gray layer
df_nonsig  <- df |> filter(!.data[[SIGNIFICANT]])
df_sig     <- df |> filter(.data[[SIGNIFICANT]])
df_top     <- df |> filter(!is.na(.data[[GENE]]))
df_smooth  <- df |> slice_sample(n = 3000)  # LOESS on a subsample for speed

p <- ggplot(df, aes(x = .data[[MEAN_EXPR]], y = .data[[LOG_FC]])) +
  geom_point(data = df_nonsig, aes(color = NON_SIGNIFICANT), alpha = 0.18, size = 0.4) +
  geom_point(data = df_sig, aes(color = SIGNIFICANT), alpha = 0.55, size = 0.85) +
  # No-change reference line and dashed 2-fold thresholds at M = ±1
  geom_hline(yintercept = 0, color = INK, linewidth = 0.6) +
  geom_hline(yintercept = c(1, -1), color = INK_SOFT, linewidth = 0.45, linetype = "dashed") +
  geom_smooth(
    data = df_smooth, method = "loess", formula = y ~ x, se = FALSE,
    color = IMPRINT_PALETTE[4], linewidth = 1.2, span = 0.5
  ) +
  geom_text(
    data = df_top, aes(label = .data[[GENE]]),
    color = INK, size = 3.0, hjust = -0.15, vjust = 0.5, check_overlap = TRUE
  ) +
  scale_color_manual(
    values = setNames(c(INK_MUTED, IMPRINT_PALETTE[1]), c(NON_SIGNIFICANT, SIGNIFICANT)),
    name   = NULL
  ) +
  guides(color = guide_legend(override.aes = list(size = 3, alpha = 1))) +
  labs(
    x     = MEAN_EXPR,
    y     = LOG_FC,
    title = "ma-differential-expression · r · ggplot2 · anyplot.ai"
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major  = element_line(color = GRID, linewidth = 0.3),
    panel.grid.minor  = element_line(color = GRID_MINOR, linewidth = 0.2),
    panel.border      = element_blank(),
    axis.line         = element_line(color = INK_SOFT, linewidth = 0.5),
    axis.title        = element_text(color = INK, size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    plot.title        = element_text(color = INK, size = 12),
    legend.background      = element_rect(fill = ELEVATED_BG, color = NA),
    legend.text            = element_text(color = INK_SOFT, size = 8),
    legend.position        = "inside",
    legend.position.inside = c(0.88, 0.88)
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
