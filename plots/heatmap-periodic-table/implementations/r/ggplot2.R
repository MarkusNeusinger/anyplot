#' anyplot.ai
#' heatmap-periodic-table: Periodic Table Property Heatmap
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(ragg)

# --- Theme tokens -----------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"
TILE_EMPTY  <- if (THEME == "light") "#CCC9C1" else "#3A3A37"

# Imprint palette (family block tints) and the imprint_seq ramp for fields
# (colored cells that fill the plot), with the stops of the active theme
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")
SEQ_FIELDS <- if (THEME == "light") {
  list(colours = c("#66E2B2", "#009E73", "#024582", "#351E45"),
       values  = c(0, 0.369, 0.803, 1))
} else {
  list(colours = c("#404C02", "#009E73", "#CDD9FF"), values = c(0, 0.487, 1))
}

# Constants
PLACEHOLDER_GROUP <- 3                    # group where La* / Ac* stand in the table
F_BLOCK_ROWS <- c(Ln = -8.5, An = -9.5)  # display rows of the detached f-block
TABLE_GROUPS  <- 1:18                     # the table always has 18 groups ...
TABLE_PERIODS <- 1:7                      # ... and 7 periods, whatever elements are present
TILE_SIZE     <- 0.89                     # square tiles, in axis units (same gap both ways)

# Columns: set these to your table's column names
SYMBOL        <- "Symbol"                          # role: symbol
ATOMIC_NUMBER <- "Atomic number"                   # role: atomic_number
GROUP         <- "Group"                           # role: group
PERIOD        <- "Period"                          # role: period
VALUE         <- "Electronegativity (Pauling scale)"  # role: value

# Data: replace this block with your own table, for example df <- read.csv("elements.csv", check.names = FALSE)
# 118 elements; f-block (La-Lu, Ac-Lr) keeps its period and a group of 3-17
df <- tibble::tibble(
  !!ATOMIC_NUMBER := c(
    1L, 2L,
    3L, 4L, 5L, 6L, 7L, 8L, 9L, 10L,
    11L, 12L, 13L, 14L, 15L, 16L, 17L, 18L,
    19L, 20L, 21L, 22L, 23L, 24L, 25L, 26L, 27L, 28L, 29L, 30L,
    31L, 32L, 33L, 34L, 35L, 36L,
    37L, 38L, 39L, 40L, 41L, 42L, 43L, 44L, 45L, 46L, 47L, 48L,
    49L, 50L, 51L, 52L, 53L, 54L,
    55L, 56L, 72L, 73L, 74L, 75L, 76L, 77L, 78L, 79L, 80L,
    81L, 82L, 83L, 84L, 85L, 86L,
    87L, 88L, 104L, 105L, 106L, 107L, 108L, 109L, 110L, 111L, 112L,
    113L, 114L, 115L, 116L, 117L, 118L,
    57L, 58L, 59L, 60L, 61L, 62L, 63L, 64L, 65L, 66L, 67L, 68L, 69L, 70L, 71L,
    89L, 90L, 91L, 92L, 93L, 94L, 95L, 96L, 97L, 98L, 99L, 100L, 101L, 102L, 103L
  ),
  !!SYMBOL := c(
    "H", "He",
    "Li", "Be", "B", "C", "N", "O", "F", "Ne",
    "Na", "Mg", "Al", "Si", "P", "S", "Cl", "Ar",
    "K", "Ca", "Sc", "Ti", "V", "Cr", "Mn", "Fe", "Co", "Ni", "Cu", "Zn",
    "Ga", "Ge", "As", "Se", "Br", "Kr",
    "Rb", "Sr", "Y", "Zr", "Nb", "Mo", "Tc", "Ru", "Rh", "Pd", "Ag", "Cd",
    "In", "Sn", "Sb", "Te", "I", "Xe",
    "Cs", "Ba", "Hf", "Ta", "W", "Re", "Os", "Ir", "Pt", "Au", "Hg",
    "Tl", "Pb", "Bi", "Po", "At", "Rn",
    "Fr", "Ra", "Rf", "Db", "Sg", "Bh", "Hs", "Mt", "Ds", "Rg", "Cn",
    "Nh", "Fl", "Mc", "Lv", "Ts", "Og",
    "La", "Ce", "Pr", "Nd", "Pm", "Sm", "Eu", "Gd", "Tb", "Dy", "Ho", "Er", "Tm", "Yb", "Lu",
    "Ac", "Th", "Pa", "U", "Np", "Pu", "Am", "Cm", "Bk", "Cf", "Es", "Fm", "Md", "No", "Lr"
  ),
  !!PERIOD := c(
    1L, 1L,
    2L, 2L, 2L, 2L, 2L, 2L, 2L, 2L,
    3L, 3L, 3L, 3L, 3L, 3L, 3L, 3L,
    4L, 4L, 4L, 4L, 4L, 4L, 4L, 4L, 4L, 4L, 4L, 4L, 4L, 4L, 4L, 4L, 4L, 4L,
    5L, 5L, 5L, 5L, 5L, 5L, 5L, 5L, 5L, 5L, 5L, 5L, 5L, 5L, 5L, 5L, 5L, 5L,
    6L, 6L, 6L, 6L, 6L, 6L, 6L, 6L, 6L, 6L, 6L, 6L, 6L, 6L, 6L, 6L, 6L,
    7L, 7L, 7L, 7L, 7L, 7L, 7L, 7L, 7L, 7L, 7L, 7L, 7L, 7L, 7L, 7L, 7L,
    6L, 6L, 6L, 6L, 6L, 6L, 6L, 6L, 6L, 6L, 6L, 6L, 6L, 6L, 6L,
    7L, 7L, 7L, 7L, 7L, 7L, 7L, 7L, 7L, 7L, 7L, 7L, 7L, 7L, 7L
  ),
  !!GROUP := c(
    1L, 18L,
    1L, 2L, 13L, 14L, 15L, 16L, 17L, 18L,
    1L, 2L, 13L, 14L, 15L, 16L, 17L, 18L,
    1L, 2L, 3L, 4L, 5L, 6L, 7L, 8L, 9L, 10L, 11L, 12L, 13L, 14L, 15L, 16L, 17L, 18L,
    1L, 2L, 3L, 4L, 5L, 6L, 7L, 8L, 9L, 10L, 11L, 12L, 13L, 14L, 15L, 16L, 17L, 18L,
    1L, 2L, 4L, 5L, 6L, 7L, 8L, 9L, 10L, 11L, 12L, 13L, 14L, 15L, 16L, 17L, 18L,
    1L, 2L, 4L, 5L, 6L, 7L, 8L, 9L, 10L, 11L, 12L, 13L, 14L, 15L, 16L, 17L, 18L,
    3L, 4L, 5L, 6L, 7L, 8L, 9L, 10L, 11L, 12L, 13L, 14L, 15L, 16L, 17L,
    3L, 4L, 5L, 6L, 7L, 8L, 9L, 10L, 11L, 12L, 13L, 14L, 15L, 16L, 17L
  ),
  !!VALUE := c(
    2.20, NA_real_,
    0.98, 1.57, 2.04, 2.55, 3.04, 3.44, 3.98, NA_real_,
    0.93, 1.31, 1.61, 1.90, 2.19, 2.58, 3.16, NA_real_,
    0.82, 1.00, 1.36, 1.54, 1.63, 1.66, 1.55, 1.83, 1.88, 1.91, 1.90, 1.65,
    1.81, 2.01, 2.18, 2.55, 2.96, 3.00,
    0.82, 0.95, 1.22, 1.33, 1.60, 2.16, 1.90, 2.20, 2.28, 2.20, 1.93, 1.69,
    1.78, 1.96, 2.05, 2.10, 2.66, 2.60,
    0.79, 0.89, 1.30, 1.50, 2.36, 1.90, 2.20, 2.20, 2.28, 2.54, 2.00,
    1.62, 2.33, 2.02, 2.00, 2.20, NA_real_,
    0.70, 0.90, NA_real_, NA_real_, NA_real_, NA_real_, NA_real_, NA_real_,
    NA_real_, NA_real_, NA_real_, NA_real_, NA_real_, NA_real_, NA_real_,
    NA_real_, NA_real_,
    1.10, 1.12, 1.13, 1.14, NA_real_, 1.17, NA_real_, 1.20, NA_real_,
    1.22, 1.23, 1.24, 1.25, NA_real_, 1.27,
    1.10, 1.30, 1.50, 1.38, 1.36, 1.28, 1.13, 1.28, 1.30, 1.30, 1.30,
    1.30, 1.30, 1.30, NA_real_
  )
)

# Plot: reads only df and the constants above
# Display coordinates: y = -period puts period 1 on top; the f-block (La-Lu,
# Ac-Lr) moves to two detached rows below the main body
an <- df[[ATOMIC_NUMBER]]
tiles <- data.frame(
  sym = df[[SYMBOL]], an = an, en = df[[VALUE]],
  dx  = as.numeric(df[[GROUP]]), dy = -as.numeric(df[[PERIOD]]),
  stringsAsFactors = FALSE
)
tiles$dy[an >= 57L & an <= 71L]  <- F_BLOCK_ROWS[["Ln"]]
tiles$dy[an >= 89L & an <= 103L] <- F_BLOCK_ROWS[["An"]]

# Placeholder tiles for La* and Ac* at group 3 of periods 6 and 7
ph_period <- c(6L, 7L)
placeholders <- data.frame(
  sym = c("†", "‡"), an = NA_integer_, en = NA_real_,
  dx = PLACEHOLDER_GROUP, dy = -ph_period,
  stringsAsFactors = FALSE
)
tiles <- rbind(tiles, placeholders)

# Text color follows the luminance of the colour each tile is filled with
en_lim   <- range(tiles$en, na.rm = TRUE)
ramp     <- scales::gradient_n_pal(SEQ_FIELDS$colours, SEQ_FIELDS$values)
tile_fill <- ifelse(is.na(tiles$en), TILE_EMPTY,
                    ramp(scales::rescale(tiles$en, from = en_lim)))
lum <- apply(grDevices::col2rgb(tile_fill) / 255, 2, function(ch) {
  ch <- ifelse(ch <= 0.03928, ch / 12.92, ((ch + 0.055) / 1.055)^2.4)
  sum(ch * c(0.2126, 0.7152, 0.0722))
})
tiles$txt_col <- ifelse(is.na(tiles$en), INK_MUTED,
                        ifelse(lum > 0.3, "#1A1A17", "#F0EFE8"))

title_str <- "heatmap-periodic-table · r · ggplot2 · anyplot.ai"

# Key for the grey tiles, shown only when the table has elements without a value
has_gap <- any(is.na(tiles$en) & !is.na(tiles$an))
key_x <- 13.3                                # empty cells of period 1, right of the colour bar
key_y <- -1

p <- ggplot(tiles, aes(x = dx, y = dy)) +

  # Element tiles: equal squares (coord_fixed below); missing values get
  # TILE_EMPTY via na.value; the dagger placeholders stand on the page color
  geom_tile(data = subset(tiles, !is.na(an)), aes(fill = en),
            width = TILE_SIZE, height = TILE_SIZE, color = NA) +

  # Element symbols, centered
  geom_text(aes(label = sym, color = txt_col),
            size = 3.3, fontface = "bold", vjust = 0.35) +

  # Atomic numbers, top-left corner (placeholders have none)
  geom_text(
    data = subset(tiles, !is.na(an)),
    aes(x = dx - 0.40, y = dy + 0.41, label = an, color = txt_col),
    size = 2.0, hjust = 0, vjust = 1
  ) +

  # Property value, bottom of the tile, only where known
  geom_text(
    data = subset(tiles, !is.na(en)),
    aes(x = dx, y = dy - 0.41, label = sprintf("%.2f", en), color = txt_col),
    size = 2.0, vjust = 0
  ) +

  # Key for the grey tiles
  (if (has_gap) annotate("tile", x = key_x, y = key_y, width = TILE_SIZE,
                         height = TILE_SIZE, fill = TILE_EMPTY)) +
  (if (has_gap) annotate("text", x = key_x + 0.7, y = key_y,
                         label = "no Pauling value", hjust = 0,
                         size = 3.0, color = INK_SOFT)) +

  scale_fill_gradientn(
    colours  = SEQ_FIELDS$colours,
    values   = SEQ_FIELDS$values,
    na.value = TILE_EMPTY,
    limits   = en_lim,
    name     = VALUE,
    guide    = guide_colorbar(
      theme = theme(legend.title.position = "top",
                    legend.key.width  = unit(3.0, "in"),
                    legend.key.height = unit(0.16, "in"))
    )
  ) +

  scale_color_identity() +

  # All 18 groups and 7 periods, whatever elements the table holds
  coord_fixed(ratio = 1, xlim = range(TABLE_GROUPS) + c(-0.5, 0.5),
              ylim = c(-10, -0.5), expand = FALSE) +
  scale_x_continuous(breaks = TABLE_GROUPS) +
  scale_y_continuous(
    breaks = c(-TABLE_PERIODS, unname(F_BLOCK_ROWS)),
    labels = c(as.character(TABLE_PERIODS), names(F_BLOCK_ROWS))
  ) +

  labs(title = title_str, x = GROUP, y = PERIOD) +

  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major  = element_blank(),
    panel.grid.minor  = element_blank(),
    panel.border      = element_blank(),
    axis.title        = element_text(color = INK, size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    axis.ticks        = element_blank(),
    plot.title        = element_text(color = INK, size = 12, face = "bold",
                                     margin = margin(b = 8)),
    plot.margin       = margin(t = 10, r = 10, b = 10, l = 10),
    legend.background = element_rect(fill = ELEVATED_BG, color = NA),
    legend.text       = element_text(color = INK_SOFT, size = 9),
    legend.title      = element_text(color = INK, size = 10),
    legend.position   = "inside",
    legend.position.inside      = c(7.5 - 0.5, 0.86) / c(18, 1),
    legend.justification.inside = c(0.5, 0.5),
    legend.direction  = "horizontal",
    legend.margin     = margin(t = 8, r = 14, b = 8, l = 14)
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
