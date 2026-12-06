#' anyplot.ai
#' scatter-categorical: Categorical Scatter Plot
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-09-05

library(ggplot2)
library(dplyr)
library(ragg)
library(palmerpenguins)

# --- Theme tokens -----------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint palette (see prompts/default-style-guide.md)
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Grid lines blended toward the background instead of full-strength INK
GRID_COLOR <- grDevices::adjustcolor(INK, alpha.f = 0.2)

# Columns: set these to your table's column names
BILL_LENGTH    <- "Bill Length (mm)"     # role: x
FLIPPER_LENGTH <- "Flipper Length (mm)"  # role: y
SPECIES        <- "Species"              # role: category

# Data: replace this block with your own table, for example df <- read.csv("penguins.csv", check.names = FALSE)
set.seed(42)
obs <- penguins %>%
  filter(!is.na(bill_length_mm), !is.na(flipper_length_mm))
df <- tibble::tibble(
  !!BILL_LENGTH    := obs$bill_length_mm,
  !!FLIPPER_LENGTH := obs$flipper_length_mm,
  !!SPECIES        := as.character(obs$species)
)

# Plot: reads only df and the constants above
df <- df %>% mutate(across(all_of(SPECIES), \(v) factor(v, levels = sort(unique(v)))))

p <- ggplot(df, aes(x = .data[[BILL_LENGTH]], y = .data[[FLIPPER_LENGTH]], fill = .data[[SPECIES]])) +
  geom_point(shape = 21, color = "white", stroke = 0.3, size = 2.5, alpha = 0.65) +
  scale_fill_manual(values = rep_len(IMPRINT_PALETTE, nlevels(df[[SPECIES]]))) +
  labs(
    title = "scatter-categorical · r · ggplot2 · anyplot.ai",
    x = BILL_LENGTH,
    y = FLIPPER_LENGTH,
    fill = SPECIES
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major  = element_line(color = GRID_COLOR, linewidth = 0.3),
    panel.grid.minor  = element_blank(),
    axis.title        = element_text(color = INK, size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    axis.ticks        = element_blank(),
    plot.title        = element_text(color = INK, size = 12, face = "plain"),
    legend.background = element_rect(fill = ELEVATED_BG, color = NA),
    legend.key        = element_rect(fill = ELEVATED_BG, color = NA),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.title      = element_text(color = INK, size = 10)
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
