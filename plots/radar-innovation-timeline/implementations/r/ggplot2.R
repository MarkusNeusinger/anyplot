#' anyplot.ai
#' radar-innovation-timeline: Innovation Radar with Time-Horizon Rings
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(ragg)

# Theme tokens — Imprint palette
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

IMPRINT_PALETTE <- c(
  "#009E73", "#C475FD", "#4467A3", "#BD8233",
  "#AE3030", "#2ABCCD", "#954477", "#99B314"
)

SWEEP <- 270  # three-quarter layout, the last quadrant stays open

# Columns: set these to your table's column names
NAME   <- "Technology"      # role: name
RING   <- "Time horizon"    # role: ring
SECTOR <- "Sector"          # role: sector
ANGLE  <- "Angle in sector" # role: x_angle

# Data: replace this block with your own table, for example df <- read.csv("radar.csv", check.names = FALSE)
# 16 technology items, one per (sector x ring) cell; the angle is the position inside the
# sector as a share of its width
df <- tibble::tibble(
  !!NAME := c(
    "LLM\nServing", "Agentic AI", "Foundation\nModels", "Spiking\nChips",
    "GitOps", "FinOps", "Edge ML", "Quantum\nCloud",
    "Zero\nTrust", "AI-Powered\nSIEM", "Homomorphic\nEncryption", "Post-Quantum\nCrypto",
    "Copilot", "Platform\nEng.", "Wasm", "Auto\nTesting"
  ),
  !!RING := rep(c("Now", "Near-term", "Mid-term", "Future"), times = 4),
  !!SECTOR := rep(c("AI & ML", "Cloud & Infra", "Security", "Dev Tools"), each = 4),
  !!ANGLE := c(0.30, 0.20, 0.20, 0.04,  0.62, 0.80, 0.80, 0.80,
               0.75, 0.75, 0.80, 0.50,  0.75, 0.22, 0.72, 0.55)
)

# Plot: reads only df and the constants above
sector_names <- unique(df[[SECTOR]])
ring_names   <- unique(df[[RING]])
n_sec        <- length(sector_names)
n_ring       <- length(ring_names)
sec_width    <- SWEEP / n_sec
sector_start <- (seq_len(n_sec) - 1) * sec_width

# Ring geometry: equal-share horizons around a small open centre
ring_edges <- 0.2 + 4.1 * (seq(0, n_ring) / n_ring)^0.8
ring_lo    <- ring_edges[seq_len(n_ring)]
ring_hi    <- ring_edges[-1]
ring_mid   <- ring_lo + (ring_hi - ring_lo) * rep(0.5, n_ring)
outer_edge <- ring_edges[n_ring + 1]

df[[SECTOR]] <- factor(df[[SECTOR]], levels = sector_names)
sec_idx  <- match(df[[SECTOR]], sector_names)
ring_idx <- match(df[[RING]], ring_names)
df$angle <- sector_start[sec_idx] + df[[ANGLE]] * sec_width
df$y     <- ring_mid[ring_idx]
# Markers grow towards the centre to convey immediacy
df$point_size <- seq(6.5, 3.5, length.out = n_ring)[ring_idx]
# Spaces push each label clear of its marker
pad <- strrep(" ", 5)
# Labels read to the right of the marker in the first three sectors, to the left in the last
right_side <- sec_idx <= n_sec - 1
df$label <- ifelse(
  right_side,
  paste0(pad, gsub("\n", paste0("\n", pad), df[[NAME]])),
  paste0(gsub("\n", paste0(pad, "\n"), df[[NAME]]), pad)
)
df$hjust <- ifelse(right_side, 0, 1)

ring_fill <- if (THEME == "light") "#E6E3DB" else "#232320"
band_df   <- tibble::tibble(ymin = ring_lo[c(TRUE, FALSE)], ymax = ring_hi[c(TRUE, FALSE)])
edge_df   <- tibble::tibble(y = ring_edges)
spoke_df  <- tibble::tibble(angle = c(sector_start, SWEEP))

# Ring names sit in the open quadrant, one per band
ring_ann_df <- tibble::tibble(angle = 350, y = ring_mid, label = ring_names)

# Sector headers outside the outermost ring boundary
sector_hdr_df <- tibble::tibble(
  angle = sector_start + sec_width / 2,
  y     = outer_edge + 0.27,
  label = sector_names
)

title_str <- "radar-innovation-timeline · r · ggplot2 · anyplot.ai"
title_sz  <- max(8L, round(12 * 67 / nchar(title_str)))

p <- ggplot() +
  geom_rect(
    data = band_df,
    aes(xmin = 0, xmax = SWEEP, ymin = ymin, ymax = ymax),
    fill = ring_fill, color = NA, alpha = 0.75
  ) +
  geom_segment(
    data = edge_df,
    aes(x = 0, xend = SWEEP, y = y, yend = y),
    color = INK_SOFT, linewidth = 0.25, alpha = 0.5
  ) +
  geom_segment(
    data = spoke_df,
    aes(x = angle, xend = angle, y = ring_edges[1], yend = outer_edge),
    color = INK_SOFT, linewidth = 0.45, alpha = 0.6
  ) +
  geom_text(
    data = sector_hdr_df,
    aes(x = angle, y = y, label = label),
    size = 3.6, fontface = "bold", color = INK, hjust = 0.5
  ) +
  geom_text(
    data = ring_ann_df,
    aes(x = angle, y = y, label = label),
    size = 3.4, color = INK_SOFT, fontface = "bold", hjust = 1
  ) +
  geom_point(
    data = df,
    aes(x = angle, y = y, color = .data[[SECTOR]], size = point_size),
    alpha = 0.95
  ) +
  scale_size_identity(guide = "none") +
  # Labels in the soft ink: the sector colour sits on the marker, and stays legible on both pages
  geom_text(
    data = df,
    aes(x = angle, y = y, label = label, hjust = hjust),
    size = 2.7, vjust = 0.5, lineheight = 0.85, color = INK, show.legend = FALSE
  ) +
  coord_polar(theta = "x", start = 0, clip = "off") +
  scale_x_continuous(limits = c(0, 360), breaks = NULL, expand = c(0, 0)) +
  scale_y_continuous(limits = c(0, outer_edge + 0.05), breaks = NULL, expand = c(0, 0), oob = scales::oob_keep) +
  scale_color_manual(values = rep_len(IMPRINT_PALETTE, n_sec), guide = guide_legend(override.aes = list(size = 5))) +
  labs(title = title_str, color = SECTOR) +
  theme_void(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    plot.title = element_text(
      color = INK, size = title_sz, hjust = 0.5,
      margin = margin(b = 4)
    ),
    legend.position   = "inside",
    legend.position.inside = c(0.02, 0.9),
    legend.justification = c(0, 1),
    legend.direction  = "vertical",
    legend.background = element_rect(
      fill = ELEVATED_BG, color = INK_SOFT, linewidth = 0.3
    ),
    legend.text     = element_text(color = INK_SOFT, size = 10),
    legend.title    = element_text(color = INK, size = 11),
    legend.key       = element_blank(),
    legend.margin    = margin(8, 10, 8, 8),
    legend.key.size = unit(0.55, "cm"),
    plot.margin     = margin(4, 4, 4, 4)
  )

# Save
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)
