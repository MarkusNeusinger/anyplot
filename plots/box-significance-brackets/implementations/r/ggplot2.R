#' anyplot.ai
#' box-significance-brackets: Box Plot with Significance Brackets for Pairwise Comparisons
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 88/100 | Created: 2026-12-23

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"
GRID        <- alpha(INK, 0.15)

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
STAR_CUTS   <- c(0.001, 0.01, 0.05)  # P thresholds for ***, ** and *
STAR_LABELS <- c("***", "**", "*", "ns")
ADJUST      <- "BH"                  # p.adjust method over all tested pairs
ADJUST_NAME <- "Benjamini-Hochberg"

# Columns: set these to your table's column names
CACHE   <- "Caching strategy"      # role: group
LATENCY <- "Request latency (ms)"  # role: value

# Data: replace this block with your own table, for example df <- read.csv("latency.csv", check.names = FALSE)
set.seed(42)
strategies <- c("No cache", "In-process LRU", "Redis cache", "CDN edge cache")
means      <- c(182, 128, 121, 74)
sds        <- c(28, 22, 20, 15)
n_per      <- 20
df <- tibble::tibble(
  !!CACHE   := rep(strategies, each = n_per),
  !!LATENCY := round(unlist(Map(\(m, s) rnorm(n_per, m, s), means, sds)), 1)
)
df[[LATENCY]][c(7, 33, 71)] <- df[[LATENCY]][c(7, 33, 71)] + c(62, 58, 44)

# Plot: reads only df and the constants above
df <- df |>
  filter(!is.na(.data[[LATENCY]]), !is.na(.data[[CACHE]])) |>
  mutate(!!CACHE := factor(.data[[CACHE]], levels = unique(.data[[CACHE]])))
groups   <- levels(df[[CACHE]])
n_groups <- length(groups)

# Pairwise t tests, SD pooled over all groups, corrected over every tested pair
pt <- pairwise.t.test(df[[LATENCY]], df[[CACHE]], pool.sd = TRUE, p.adjust.method = ADJUST)
pairs <- if (n_groups > 1) as.data.frame(t(combn(n_groups, 2))) else data.frame(V1 = integer(), V2 = integer())
names(pairs) <- c("i", "j")
pairs$p <- vapply(seq_len(nrow(pairs)), \(k) pt$p.value[groups[pairs$j[k]], groups[pairs$i[k]]], numeric(1))
pairs$label <- as.character(cut(pairs$p, breaks = c(-Inf, STAR_CUTS, Inf), labels = STAR_LABELS, right = TRUE))
# Shortest spans first; within a span, alternate pairs first so that disjoint brackets share a level
pairs <- pairs |> arrange(j - i, (i - 1) %% 2, i)

# Bracket heights: each sits above every mark and every lower bracket within its span
lo         <- min(df[[LATENCY]])
hi         <- max(df[[LATENCY]])
data_range <- hi - lo
step       <- data_range * 0.1
tick       <- data_range * 0.02
group_top  <- tapply(df[[LATENCY]], df[[CACHE]], max)
pairs$y    <- rep(NA_real_, nrow(pairs))
for (k in seq_len(nrow(pairs))) {
  span      <- pairs$i[k]:pairs$j[k]
  base      <- max(group_top[span], na.rm = TRUE)
  below     <- seq_len(k - 1)
  crossing  <- below[pairs$i[below] <= pairs$j[k] & pairs$j[below] >= pairs$i[k]]
  if (length(crossing) > 0) base <- max(base, pairs$y[crossing])
  pairs$y[k] <- base + step
}

brackets <- bind_rows(
  tibble::tibble(x = pairs$i, xend = pairs$j, y = pairs$y, yend = pairs$y),
  tibble::tibble(x = pairs$i, xend = pairs$i, y = pairs$y, yend = pairs$y - tick),
  tibble::tibble(x = pairs$j, xend = pairs$j, y = pairs$y, yend = pairs$y - tick)
)
labels_df <- tibble::tibble(x = (pairs$i + pairs$j) / 2, y = pairs$y, label = pairs$label,
                            sig = pairs$p <= max(STAR_CUTS))
y_top <- if (nrow(pairs) > 0) max(pairs$y) + step * 0.7 else hi + step

caption <- sprintf(
  "Pairwise t tests with SD pooled over all %d groups; %s correction over all %d pairs.   * P ≤ %s   ** P ≤ %s   *** P ≤ %s   ns P > %s",
  n_groups, ADJUST_NAME, nrow(pairs), STAR_CUTS[3], STAR_CUTS[2], STAR_CUTS[1], STAR_CUTS[3]
)

p <- ggplot(df, aes(x = .data[[CACHE]], y = .data[[LATENCY]], fill = .data[[CACHE]])) +
  geom_boxplot(width = 0.58, alpha = 0.85, color = INK_SOFT, box.linewidth = 0.45,
               whisker.linewidth = 0.45, median.linewidth = 0.9, staplewidth = 0.3,
               outlier.shape = 21, outlier.size = 2.4, outlier.stroke = 0.5,
               outlier.colour = INK_SOFT) +
  geom_segment(data = brackets, aes(x = x, xend = xend, y = y, yend = yend),
               inherit.aes = FALSE, color = INK, linewidth = 0.45) +
  geom_text(data = labels_df, aes(x = x, y = y, label = label, fontface = ifelse(sig, "bold", "plain")),
            inherit.aes = FALSE, color = INK, size = ifelse(labels_df$sig, 4.2, 3.2),
            vjust = ifelse(labels_df$sig, -0.05, -0.45)) +
  scale_fill_manual(values = IMPRINT_PALETTE, guide = "none") +
  scale_y_continuous(limits = c(lo - data_range * 0.04, y_top), expand = expansion(mult = c(0, 0)),
                     breaks = scales::breaks_pretty(n = 8)) +
  labs(x = CACHE, y = LATENCY, caption = caption,
       title = "box-significance-brackets · r · ggplot2 · anyplot.ai") +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.y = element_line(color = GRID, linewidth = 0.3),
    panel.grid.major.x = element_blank(),
    panel.grid.minor   = element_blank(),
    axis.line          = element_line(color = INK_SOFT, linewidth = 0.4),
    axis.ticks         = element_blank(),
    axis.title         = element_text(color = INK, size = 10),
    axis.title.x       = element_text(margin = margin(t = 6)),
    axis.title.y       = element_text(margin = margin(r = 6)),
    axis.text          = element_text(color = INK_SOFT, size = 8),
    axis.text.x        = element_text(color = INK, size = 9),
    plot.title         = element_text(color = INK, size = 12, face = "bold", margin = margin(b = 8)),
    plot.caption       = element_text(color = INK_MUTED, size = 7, hjust = 0, margin = margin(t = 8)),
    plot.caption.position = "plot",
    plot.title.position   = "plot",
    plot.margin        = margin(12, 16, 10, 12)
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
