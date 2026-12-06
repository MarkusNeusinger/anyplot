#' anyplot.ai
#' sequence-logo-basic: Sequence Logo for Motif Visualization
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-03

library(ggplot2)
library(dplyr)
library(ragg)


# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Constants
# DNA color scheme — Imprint palette with semantic mapping
# Bioinformatics convention: A=green, C=blue, G=ochre/yellow, T=red
DNA_COLORS <- c(
  "A" = "#009E73",  # Imprint position 1 - green
  "C" = "#4467A3",  # Imprint position 3 - blue
  "G" = "#BD8233",  # Imprint position 4 - ochre
  "T" = "#AE3030"   # Imprint position 5 - matte red
)

# Columns: set these to your table's column names
POSITION  <- "Position"   # role: position
LETTER    <- "Nucleotide"  # role: letter
FREQUENCY <- "Frequency"  # role: frequency

# Data: replace this block with your own table, for example df <- read.csv("motif.csv", check.names = FALSE)
# TATA-box transcription factor binding site (12 positions); positions 2-8 are the TATAAATA core
set.seed(42)
df <- tibble::tibble(
  !!POSITION  := rep(1:12, each = 4),
  !!LETTER    := rep(c("A", "C", "G", "T"), times = 12),
  !!FREQUENCY := c(
    0.22, 0.28, 0.28, 0.22,  # 1: upstream flank
    0.03, 0.04, 0.04, 0.89,  # 2: T
    0.88, 0.04, 0.04, 0.04,  # 3: A
    0.04, 0.04, 0.04, 0.88,  # 4: T
    0.86, 0.04, 0.05, 0.05,  # 5: A
    0.84, 0.05, 0.06, 0.05,  # 6: A
    0.04, 0.05, 0.04, 0.87,  # 7: T
    0.80, 0.07, 0.07, 0.06,  # 8: A
    0.12, 0.15, 0.13, 0.60,  # 9: moderate T
    0.40, 0.15, 0.30, 0.15,  # 10: moderate A/G
    0.26, 0.24, 0.26, 0.24,  # 11: nearly uniform
    0.24, 0.28, 0.24, 0.24   # 12: low information
  )
)

# Plot: reads only df and the constants above
# Information content per position: IC = log2(alphabet size) - H, H = -sum(f * log2(f))
# Letter height within a stack = frequency * IC, most frequent letter on top
max_bits <- log2(n_distinct(df[[LETTER]]))
stacks <- df %>%
  filter(!is.na(.data[[FREQUENCY]])) %>%
  group_by(.data[[POSITION]]) %>%
  mutate(
    freq   = .data[[FREQUENCY]] / sum(.data[[FREQUENCY]]),
    H      = -sum(ifelse(freq > 0, freq * log2(freq), 0)),
    IC     = max(max_bits - H, 0),
    height = freq * IC
  ) %>%
  ungroup() %>%
  arrange(.data[[POSITION]], .data[[FREQUENCY]]) %>%
  group_by(.data[[POSITION]]) %>%
  mutate(
    y_bottom = cumsum(lag(height, default = 0))
  ) %>%
  ungroup()

# Glyph outlines: real letter shapes from the system font, stretched per stack slot
font <- systemfonts::match_fonts("Liberation Sans", weight = "bold")
glyph_shapes <- do.call(rbind, lapply(unique(df[[LETTER]]), function(l) {
  idx <- systemfonts::glyph_info(substr(l, 1, 1), path = font$path, index = font$index, size = 100)$index
  o   <- systemfonts::glyph_outline(idx, path = font$path, index = font$index, size = 100)
  data.frame(
    glyph_letter = l,
    pt      = seq_along(o$x),
    contour = o$contour,
    gx      = (o$x - min(o$x)) / (max(o$x) - min(o$x)),
    gy      = (o$y - min(o$y)) / (max(o$y) - min(o$y))
  )
}))

# One polygon per letter, scaled to fill its slot (width x frequency * IC)
glyph_df <- stacks %>%
  inner_join(glyph_shapes, by = setNames("glyph_letter", LETTER), relationship = "many-to-many") %>%
  arrange(.data[[POSITION]], .data[[LETTER]], pt) %>%
  mutate(
    x   = .data[[POSITION]] - 0.45 + gx * 0.9,
    y   = y_bottom + gy * height,
    grp = paste(.data[[POSITION]], .data[[LETTER]])
  )

# Title — 46 chars < 67 baseline so no size shrinkage needed
title_str <- "sequence-logo-basic · r · ggplot2 · anyplot.ai"

# Figure
p <- ggplot(glyph_df) +
  geom_polygon(
    aes(x = x, y = y, group = grp, subgroup = contour, fill = .data[[LETTER]]),
    color = NA
  ) +
  scale_fill_manual(
    values = DNA_COLORS,
    name   = LETTER
  ) +
  scale_x_continuous(
    breaks = sort(unique(df[[POSITION]])),
    expand = c(0.025, 0)
  ) +
  scale_y_continuous(
    limits = c(0, max_bits * 1.025),
    expand = c(0, 0),
    breaks = seq(0, max_bits, by = 0.5)
  ) +
  labs(
    x     = POSITION,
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
