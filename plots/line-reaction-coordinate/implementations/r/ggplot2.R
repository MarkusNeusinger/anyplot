#' anyplot.ai
#' line-reaction-coordinate: Reaction Coordinate Energy Diagram
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 86/100 | Updated: 2027-01-01

library(ggplot2)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"
IMPRINT_PALETTE <- c(
  "#009E73", "#C475FD", "#4467A3", "#BD8233",
  "#AE3030", "#2ABCCD", "#954477", "#99B314"
)

# Columns: set these to your table's column names
REACTION_COORDINATE <- "Reaction Coordinate"       # role: reaction_coordinate
ENERGY              <- "Potential Energy (kJ/mol)"  # role: energy

# Data: replace this block with your own table, for example df <- read.csv("energy.csv", check.names = FALSE)
# Single-step exothermic reaction: reactants 50, transition state 120, products 20 kJ/mol
set.seed(42)
reaction_x <- seq(0, 1, length.out = 301)
spl <- splinefunH(c(0, 0.2, 0.5, 0.8, 1.0), c(50, 50, 120, 20, 20),
                  m = rep(0, 5))
df <- tibble::tibble(
  !!REACTION_COORDINATE := reaction_x,
  !!ENERGY              := spl(reaction_x)
)

# Plot: reads only df and the constants above
x_vals      <- df[[REACTION_COORDINATE]]
e_vals      <- df[[ENERGY]]
x_ts        <- x_vals[which.max(e_vals)]
e_ts        <- max(e_vals, na.rm = TRUE)
e_reactant  <- e_vals[1]
e_product   <- e_vals[length(e_vals)]
ea          <- e_ts - e_reactant
delta_h     <- e_product - e_reactant
x_span      <- diff(range(x_vals))
x_min       <- min(x_vals)
x_dh        <- x_min + 0.84 * x_span
x_ea        <- x_min + 0.4 * (x_ts - x_min)

plot_title  <- "line-reaction-coordinate · r · ggplot2 · anyplot.ai"
title_size  <- max(8, round(12 * 67 / nchar(plot_title)))
GRID        <- alpha(INK, 0.15)

p <- ggplot(df, aes(x = .data[[REACTION_COORDINATE]], y = .data[[ENERGY]])) +
  # Dashed reference lines for reactant and product energy levels
  geom_hline(yintercept = e_reactant, linetype = "dashed",
             color = INK_MUTED, linewidth = 0.5) +
  geom_hline(yintercept = e_product, linetype = "dashed",
             color = INK_MUTED, linewidth = 0.5) +
  # Dashed line at the transition state level, from the Ea arrow to the peak
  annotate("segment",
           x = x_ea, xend = x_ts, y = e_ts, yend = e_ts,
           linetype = "dashed", color = INK_MUTED, linewidth = 0.5) +
  # Main energy curve
  geom_line(color = IMPRINT_PALETTE[1], linewidth = 1.4) +
  # Transition state peak marker, drawn above the curve
  annotate("point",
           x = x_ts, y = e_ts,
           color = IMPRINT_PALETTE[1], size = 3, shape = 21,
           fill = PAGE_BG, stroke = 1.2) +
  # Activation energy arrow (Ea): vertical from reactant level to TS level
  annotate("segment",
           x = x_ea, xend = x_ea,
           y = e_reactant, yend = e_ts,
           arrow = arrow(ends = "both", length = unit(0.12, "cm"),
                         type = "closed"),
           color = IMPRINT_PALETTE[3], linewidth = 0.7) +
  annotate("text",
           x = x_ea - 0.02 * x_span, y = e_reactant + 0.5 * ea,
           label = paste0("Ea = ", ea, " kJ/mol"),
           color = IMPRINT_PALETTE[3], size = 3.6, hjust = 1) +
  # ΔH arrow: vertical from reactant level to product level
  annotate("segment",
           x = x_dh, xend = x_dh,
           y = e_reactant, yend = e_product,
           arrow = arrow(ends = "both", length = unit(0.12, "cm"),
                         type = "closed"),
           color = IMPRINT_PALETTE[5], linewidth = 0.7) +
  annotate("text",
           x = x_dh + 0.02 * x_span, y = e_product + 0.6 * abs(delta_h),
           label = paste0("ΔH =\n", delta_h, " kJ/mol"),
           color = IMPRINT_PALETTE[5], size = 3.6, hjust = 0,
           lineheight = 0.9) +
  # Labels: Reactants, Transition State, Products
  annotate("text",
           x = x_min + 0.07 * x_span, y = e_reactant + 5,
           label = "Reactants", color = INK, size = 3.8, fontface = "bold",
           hjust = 0.5) +
  annotate("text",
           x = x_ts, y = e_ts + 7,
           label = "Transition\nState", color = INK, size = 3.6,
           hjust = 0.5, vjust = 0, lineheight = 0.9) +
  annotate("text",
           x = x_min + 0.93 * x_span, y = e_product + 5,
           label = "Products", color = INK, size = 3.8, fontface = "bold",
           hjust = 0.5, vjust = 0) +
  labs(
    title = plot_title,
    x     = REACTION_COORDINATE,
    y     = ENERGY
  ) +
  scale_x_continuous(
    breaks = seq(0, 1, by = 0.25),
    expand = c(0.01, 0.01)
  ) +
  scale_y_continuous(
    breaks = seq(0, ceiling(e_ts / 20) * 20, by = 20),
    expand = expansion(mult = c(0.05, 0.12))
  ) +
  coord_cartesian(clip = "off") +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major  = element_line(color = GRID, linewidth = 0.3),
    panel.grid.minor  = element_blank(),
    panel.border      = element_blank(),
    axis.line         = element_line(color = INK_SOFT, linewidth = 0.5),
    axis.ticks        = element_line(color = INK_SOFT, linewidth = 0.4),
    axis.title        = element_text(color = INK, size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    plot.title        = element_text(color = INK, size = title_size,
                                     margin = margin(b = 10)),
    plot.margin       = margin(t = 20, r = 20, b = 15, l = 15)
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
