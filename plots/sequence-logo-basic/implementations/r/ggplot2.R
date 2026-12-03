#' anyplot.ai
#' sequence-logo-basic: Sequence Logo for Motif Visualization
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-06-02

library(ggplot2)
library(dplyr)
library(ragg)

set.seed(42)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# DNA color scheme — Imprint palette with semantic mapping
# Bioinformatics convention: A=green, C=blue, G=ochre/yellow, T=red
DNA_COLORS <- c(
  "A" = "#009E73",  # Imprint position 1 - green
  "C" = "#4467A3",  # Imprint position 3 - blue
  "G" = "#BD8233",  # Imprint position 4 - ochre
  "T" = "#AE3030"   # Imprint position 5 - matte red
)

# TATA-box transcription factor binding site motif (12 positions)
# Positions 2-8 represent the conserved TATAAATA core
motif_df <- data.frame(
  position = rep(1:12, each = 4),
  letter   = rep(c("A", "C", "G", "T"), times = 12),
  frequency = c(
    # Pos 1: low information (upstream flank)
    0.22, 0.28, 0.28, 0.22,
    # Pos 2: T-conserved
    0.03, 0.04, 0.04, 0.89,
    # Pos 3: A-conserved
    0.88, 0.04, 0.04, 0.04,
    # Pos 4: T-conserved
    0.04, 0.04, 0.04, 0.88,
    # Pos 5: A-conserved
    0.86, 0.04, 0.05, 0.05,
    # Pos 6: A-conserved
    0.84, 0.05, 0.06, 0.05,
    # Pos 7: T-conserved
    0.04, 0.05, 0.04, 0.87,
    # Pos 8: A-conserved
    0.80, 0.07, 0.07, 0.06,
    # Pos 9: moderate T (downstream)
    0.12, 0.15, 0.13, 0.60,
    # Pos 10: moderate A/G
    0.40, 0.15, 0.30, 0.15,
    # Pos 11: nearly uniform
    0.26, 0.24, 0.26, 0.24,
    # Pos 12: low information
    0.24, 0.28, 0.24, 0.24
  )
)

# Information content per position: IC = 2 - H, H = -sum(f * log2(f))
# Letter height within stack = frequency * IC
motif_df <- motif_df %>%
  group_by(position) %>%
  mutate(
    H      = -sum(ifelse(frequency > 0, frequency * log2(frequency), 0)),
    IC     = 2 - H,
    height = frequency * IC
  ) %>%
  ungroup() %>%
  # Sort ascending by frequency: lowest at bottom, highest on top
  arrange(position, frequency) %>%
  group_by(position) %>%
  mutate(
    y_bottom = cumsum(lag(height, default = 0)),
    y_top    = cumsum(height)
  ) %>%
  ungroup()

# Glyph outlines: real letter shapes from the system font, stretched per stack slot
font <- systemfonts::match_fonts("Liberation Sans", weight = "bold")
glyph_shapes <- do.call(rbind, lapply(c("A", "C", "G", "T"), function(l) {
  idx <- systemfonts::glyph_info(l, path = font$path, index = font$index, size = 100)$index
  o   <- systemfonts::glyph_outline(idx, path = font$path, index = font$index, size = 100)
  data.frame(
    letter  = l,
    pt      = seq_along(o$x),
    contour = o$contour,
    gx      = (o$x - min(o$x)) / (max(o$x) - min(o$x)),
    gy      = (o$y - min(o$y)) / (max(o$y) - min(o$y))
  )
}))

# One polygon per letter, scaled to fill its bar slot (width x frequency * IC)
glyph_df <- inner_join(motif_df, glyph_shapes, by = "letter", relationship = "many-to-many") %>%
  arrange(position, letter, pt) %>%
  mutate(
    x   = position - 0.45 + gx * 0.9,
    y   = y_bottom + gy * height,
    grp = paste(position, letter)
  )

# Title — 46 chars < 67 baseline so no size shrinkage needed
title_str <- "sequence-logo-basic · r · ggplot2 · anyplot.ai"

# Plot
p <- ggplot(glyph_df) +
  geom_polygon(
    aes(x = x, y = y, group = grp, subgroup = contour, fill = letter),
    color = NA
  ) +
  scale_fill_manual(
    values = DNA_COLORS,
    name   = "Nucleotide"
  ) +
  scale_x_continuous(
    breaks = 1:12,
    expand = c(0.025, 0)
  ) +
  scale_y_continuous(
    limits = c(0, 2.05),
    expand = c(0, 0),
    breaks = seq(0, 2, by = 0.5)
  ) +
  labs(
    x     = "Position",
    y     = "Information content (bits)",
    title = title_str
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG,    color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG,    color = NA),
    panel.grid.major.y = element_line(color = INK_SOFT,  linewidth = 0.15),
    panel.grid.major.x = element_blank(),
    panel.grid.minor   = element_blank(),
    panel.border       = element_blank(),
    axis.line          = element_line(color = INK_SOFT,  linewidth = 0.4),
    axis.title         = element_text(color = INK,       size = 10),
    axis.text          = element_text(color = INK_SOFT,  size = 8),
    plot.title         = element_text(color = INK,       size = 12,
                                      face = "bold", margin = margin(b = 8)),
    legend.background  = element_rect(fill = ELEVATED_BG, color = INK_SOFT,
                                      linewidth = 0.3),
    legend.text        = element_text(color = INK_SOFT,  size = 8),
    legend.title       = element_text(color = INK,       size = 10),
    legend.position    = "right",
    legend.key.size    = unit(12, "pt"),
    plot.margin        = margin(12, 12, 8, 8, "pt")
  )

# Save — ragg device, exact canvas 3200 x 1800 px
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)
