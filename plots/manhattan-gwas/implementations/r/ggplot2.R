#' anyplot.ai
#' manhattan-gwas: Manhattan Plot for GWAS
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 88/100 | Updated: 2026-12-07

library(ggplot2)
library(dplyr)
library(ragg)

# --- Theme tokens -----------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)  # INK at 15 %, the style guide's grid tone
# Imprint palette
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")
ANYPLOT_AMBER <- "#DDCC77"

# Columns: set these to your table's column names
CHROMOSOME <- "Chromosome"  # role: chromosome
POSITION   <- "Position"    # role: position
P_VALUE    <- "P-value"     # role: p_value

# Data: replace this block with your own table, for example df <- read.csv("gwas.csv", check.names = FALSE)
set.seed(42)
chr_lengths <- c(
  249, 243, 198, 191, 180, 171, 159, 145, 138, 133,
  135, 133, 114, 107, 102, 90, 83, 80, 59, 63, 48, 51
)  # approximate human chromosome lengths (Mb), chromosomes 1-22
snps_per_chr <- round(9000 * chr_lengths / sum(chr_lengths))
snps <- lapply(seq_along(chr_lengths), function(i) {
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
  spread_bp   <- rnorm(24, 0, 1.5e6)
  lead_pos    <- sample(seq_len(chr_lengths[chr] * 1e6), 1)
  cluster_pos <- pmin(pmax(lead_pos + spread_bp, 1), chr_lengths[chr] * 1e6)
  cluster_log <- pmax(0.1, lead_log - abs(spread_bp) / 4e5 + rnorm(24, 0, 0.3))
  tibble::tibble(
    !!CHROMOSOME := chr,
    !!POSITION   := round(cluster_pos),
    !!P_VALUE    := 10^(-cluster_log)
  )
}, peak_chr, peak_lead_log) %>% bind_rows()
df <- bind_rows(snps, peaks)

# Plot: reads only df and the constants above
# Cumulative genomic x: chromosomes laid end to end, each as long as its last variant
chr_info <- df %>%
  group_by(.data[[CHROMOSOME]]) %>%
  summarise(extent = max(.data[[POSITION]]), .groups = "drop") %>%
  mutate(offset = lag(cumsum(extent), default = 0),
         center = offset + extent / 2)

gwas <- df %>%
  left_join(chr_info, by = CHROMOSOME) %>%
  mutate(bp_cum    = .data[[POSITION]] + offset,
         neg_log_p = -log10(.data[[P_VALUE]]),
         parity    = ifelse(.data[[CHROMOSOME]] %% 2 == 0, "even", "odd"))

genome_wide_line <- -log10(5e-8)
suggestive_line  <- -log10(1e-5)
sig_hits         <- gwas %>% filter(.data[[P_VALUE]] < 5e-8)
lead_snps <- sig_hits %>%
  group_by(.data[[CHROMOSOME]]) %>%
  slice_max(neg_log_p, n = 1, with_ties = FALSE) %>%
  ungroup()
x_left <- min(gwas$bp_cum)

p <- ggplot(gwas, aes(x = bp_cum, y = neg_log_p, color = parity)) +
  geom_hline(yintercept = suggestive_line, linetype = "dotted",
             color = ANYPLOT_AMBER, linewidth = 0.8) +
  geom_hline(yintercept = genome_wide_line, linetype = "dashed",
             color = IMPRINT_PALETTE[5], linewidth = 0.6) +
  geom_point(size = 0.6, alpha = 0.65) +
  geom_point(data = sig_hits, color = IMPRINT_PALETTE[5], size = 2.2, alpha = 0.9) +
  geom_text(data = lead_snps, aes(label = paste0("chr", .data[[CHROMOSOME]])),
            color = INK, size = 2.6, fontface = "bold", vjust = -0.9) +
  annotate("text", x = x_left, y = genome_wide_line + 0.25, hjust = 0, vjust = 0,
           label = "Genome-wide significance (p = 5e-8)",
           color = IMPRINT_PALETTE[5], size = 2.6, fontface = "bold") +
  annotate("text", x = x_left, y = suggestive_line + 0.25, hjust = 0, vjust = 0,
           label = "Suggestive (p = 1e-5)",
           color = INK_SOFT, size = 2.6, fontface = "bold") +
  scale_color_manual(values = c(odd = IMPRINT_PALETTE[1], even = IMPRINT_PALETTE[3])) +
  scale_x_continuous(breaks = chr_info$center, labels = chr_info[[CHROMOSOME]],
                     guide = guide_axis(n.dodge = 2),
                     expand = expansion(mult = 0.01)) +
  scale_y_continuous(expand = expansion(mult = c(0, 0.12))) +
  labs(
    title = "manhattan-gwas · r · ggplot2 · anyplot.ai",
    x     = CHROMOSOME,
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
    axis.text          = element_text(color = INK_SOFT, size = 8),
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
