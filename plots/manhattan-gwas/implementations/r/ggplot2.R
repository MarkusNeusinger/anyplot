#' anyplot.ai
#' manhattan-gwas: Manhattan Plot for GWAS
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-09-05

library(ggplot2)
library(dplyr)
library(ragg)

# --- Theme tokens -----------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")
GRID        <- alpha(INK, 0.15)
ANYPLOT_AMBER <- "#DDCC77"

# --- Constants ---------------------------------------------------------------
GENOME_WIDE_P <- 5e-8   # conventional genome-wide significance threshold
SUGGESTIVE_P  <- 1e-5   # conventional suggestive threshold

# Columns: set these to your table's column names
CHROMOSOME <- "chromosome"  # role: chromosome
POSITION   <- "position"    # role: position
P_VALUE    <- "p_value"     # role: p_value

# Data: replace this block with your own table, for example df <- read.csv("gwas.csv", check.names = FALSE)
set.seed(42)
chr_lengths <- c(
  249, 243, 198, 191, 180, 171, 159, 145, 138, 133,
  135, 133, 114, 107, 102, 90, 83, 80, 59, 63, 48, 51
)
n_chr <- length(chr_lengths)
snps_per_chr <- round(9000 * chr_lengths / sum(chr_lengths))
snps <- lapply(1:n_chr, function(i) {
  tibble::tibble(
    !!CHROMOSOME := i,
    !!POSITION   := sort(sample(seq_len(chr_lengths[i] * 1e6), snps_per_chr[i])),
    !!P_VALUE    := runif(snps_per_chr[i])
  )
}) %>% bind_rows()

# Simulated GWAS hits: clusters of low p-values around a few causal loci
peak_chr      <- c(3, 8, 14, 19)
peak_lead_log <- c(12.0, 9.2, 15.4, 7.8)
peaks <- Map(function(chr, lead_log) {
  cluster_size <- 24
  spread_bp    <- rnorm(cluster_size, 0, 1.5e6)
  lead_pos     <- sample(seq_len(chr_lengths[chr] * 1e6), 1)
  cluster_pos  <- pmin(pmax(lead_pos + spread_bp, 1), chr_lengths[chr] * 1e6)
  cluster_log  <- pmax(0.1, lead_log - abs(spread_bp) / 4e5 + rnorm(cluster_size, 0, 0.3))
  tibble::tibble(
    !!CHROMOSOME := chr,
    !!POSITION   := round(cluster_pos),
    !!P_VALUE    := 10^(-cluster_log)
  )
}, peak_chr, peak_lead_log) %>% bind_rows()
df <- bind_rows(snps, peaks)

# Plot: reads only df and the constants above
# Chromosome extents come from the data: each chromosome spans to its last position.
chr_info <- df %>%
  group_by(.data[[CHROMOSOME]]) %>%
  summarise(length_bp = max(.data[[POSITION]], na.rm = TRUE), .groups = "drop") %>%
  arrange(.data[[CHROMOSOME]]) %>%
  mutate(rank   = row_number(),
         offset = lag(cumsum(length_bp), default = 0),
         center = offset + length_bp / 2,
         parity = ifelse(rank %% 2 == 0, "even", "odd"))

gwas <- df %>%
  left_join(chr_info, by = CHROMOSOME) %>%
  mutate(bp_cum    = .data[[POSITION]] + offset,
         neg_log_p = -log10(.data[[P_VALUE]]))

# Thin the x labels where neighbouring chromosome centres would collide
min_gap   <- 0.03 * (max(gwas$bp_cum, na.rm = TRUE) - min(gwas$bp_cum, na.rm = TRUE))
keep      <- logical(nrow(chr_info))
last_kept <- -Inf
for (i in seq_len(nrow(chr_info))) {
  if (chr_info$center[i] - last_kept >= min_gap) {
    keep[i]   <- TRUE
    last_kept <- chr_info$center[i]
  }
}
chr_labels <- ifelse(keep, as.character(chr_info[[CHROMOSOME]]), "")

genome_wide_line <- -log10(GENOME_WIDE_P)
suggestive_line  <- -log10(SUGGESTIVE_P)
sig_hits         <- gwas %>% filter(.data[[P_VALUE]] < GENOME_WIDE_P)

# Lead SNP (highest -log10 p) per significant locus, for peak annotation
lead_snps <- sig_hits %>%
  group_by(.data[[CHROMOSOME]]) %>%
  slice_max(neg_log_p, n = 1, with_ties = FALSE) %>%
  ungroup()

p <- ggplot(gwas, aes(x = bp_cum, y = neg_log_p, color = parity)) +
  geom_hline(yintercept = suggestive_line, linetype = "dotted",
             color = ANYPLOT_AMBER, linewidth = 0.5) +
  geom_hline(yintercept = genome_wide_line, linetype = "dashed",
             color = IMPRINT_PALETTE[5], linewidth = 0.6) +
  geom_point(size = 0.6, alpha = 0.65) +
  geom_point(data = sig_hits, aes(x = bp_cum, y = neg_log_p),
             color = IMPRINT_PALETTE[5], size = 2.2, alpha = 0.9, inherit.aes = FALSE) +
  geom_text(data = lead_snps, aes(x = bp_cum, y = neg_log_p,
                                  label = paste0("chr", .data[[CHROMOSOME]])),
            color = INK, size = 2.6, fontface = "bold", vjust = -0.9, inherit.aes = FALSE) +
  scale_color_manual(values = c(odd = IMPRINT_PALETTE[1], even = IMPRINT_PALETTE[3])) +
  scale_x_continuous(breaks = chr_info$center, labels = chr_labels,
                     expand = expansion(mult = 0.01)) +
  scale_y_continuous(expand = expansion(mult = c(0, 0.12))) +
  labs(
    title = "manhattan-gwas · r · ggplot2 · anyplot.ai",
    x     = "Chromosome",
    y     = expression(-log[10](italic(p) * "-value"))
  ) +
  guides(color = "none") +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.x = element_blank(),
    panel.grid.minor.x = element_blank(),
    panel.grid.minor.y = element_blank(),
    panel.grid.major.y = element_line(color = GRID, linewidth = 0.3),
    axis.title         = element_text(color = INK, size = 10),
    axis.text.y        = element_text(color = INK_SOFT, size = 8),
    axis.text.x        = element_text(color = INK_SOFT, size = 6.5),
    plot.title         = element_text(color = INK, size = 12)
  )

# --- Save --------------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)
