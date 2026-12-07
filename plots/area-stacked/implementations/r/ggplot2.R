#' anyplot.ai
#' area-stacked: Stacked Area Chart
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(scales)
library(ragg)

# Theme tokens
THEME    <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG  <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK      <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID     <- alpha(INK, 0.15)

# Imprint palette, canonical order (prompts/default-style-guide.md "Categorical Palette")
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
YEAR    <- "Year"                                                         # role: x
SECTORS <- c("Industrial", "Transportation", "Residential", "Commercial", "Agriculture")  # role: y
SECTOR  <- "Sector"                                                       # role: category
ENERGY  <- "Energy Consumption (TWh)"                                     # role: extra

# Data: replace this block with your own table, for example df <- read.csv("energy.csv", check.names = FALSE)
set.seed(42)
years     <- 2010:2024
base_twh  <- c(220, 150, 130, 90, 40)
trend_twh <- c(-1.5, 2.2, 1.6, 1.1, 0.3)  # electrification shifts share toward transport/residential

consumption <- vapply(seq_along(SECTORS), function(i) {
  pmax(base_twh[i] + trend_twh[i] * (years - years[1]) + rnorm(length(years), 0, 4), 5)
}, numeric(length(years)))
colnames(consumption) <- SECTORS

df <- tibble::tibble(!!YEAR := years, tibble::as_tibble(consumption))

# Plot: reads only df and the constants above
long <- tidyr::pivot_longer(df, cols = all_of(SECTORS), names_to = SECTOR, values_to = ENERGY)
long[[SECTOR]] <- factor(long[[SECTOR]], levels = SECTORS)

p <- ggplot(long, aes(x = .data[[YEAR]], y = .data[[ENERGY]], fill = .data[[SECTOR]])) +
  geom_area(position = position_stack(reverse = TRUE), color = PAGE_BG, linewidth = 0.3) +
  scale_fill_manual(values = rep_len(IMPRINT_PALETTE, nlevels(long[[SECTOR]])), guide = guide_legend(reverse = TRUE)) +
  scale_x_continuous(breaks = breaks_width(2), expand = c(0, 0)) +
  scale_y_continuous(labels = label_number(),
                     expand = expansion(mult = c(0, 0.05))) +
  labs(
    title = "area-stacked · r · ggplot2 · anyplot.ai",
    x     = YEAR,
    y     = ENERGY,
    fill  = SECTOR
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.x = element_blank(),
    panel.grid.minor   = element_blank(),
    panel.grid.major.y = element_line(color = GRID, linewidth = 0.3),
    axis.line          = element_line(color = INK_SOFT, linewidth = 0.3),
    axis.ticks         = element_blank(),
    axis.title         = element_text(color = INK, size = 10),
    axis.text          = element_text(color = INK_SOFT, size = 8),
    plot.title         = element_text(color = INK, size = 12),
    legend.background  = element_blank(),
    legend.key         = element_blank(),
    legend.text        = element_text(color = INK_SOFT, size = 8),
    legend.title       = element_text(color = INK, size = 10),
    legend.position    = "right"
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
