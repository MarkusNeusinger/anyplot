#' anyplot.ai
#' column-stratigraphic: Stratigraphic Column with Lithology Patterns
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-07

library(ggplot2)
library(dplyr)
library(tibble)
library(ragg)

set.seed(42)

# --- Theme tokens -----------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint palette — canonical order, first series ALWAYS #009E73.
# Lithology is encoded primarily by the FGDC/USGS-style fill pattern; the colour
# is a secondary tint, so the categories take the Imprint palette in order.
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Fill-pattern symbols, assigned to the lithologies in order of first appearance.
PATTERNS <- c("stipple", "laminae", "brick", "dash", "clast")
P_STIPPLE <- PATTERNS[1]; P_LAMINAE <- PATTERNS[2]; P_BRICK <- PATTERNS[3]
P_DASH <- PATTERNS[4]; P_CLAST <- PATTERNS[5]

# Columns: set these to your table's column names
TOP       <- "top"        # role: top
BOTTOM    <- "bottom"     # role: bottom
LITHOLOGY <- "lithology"  # role: lithology
FORMATION <- "formation"  # role: formation
AGE       <- "age"        # role: age

# Data: a synthetic borehole section (depth in m increases downward); replace with your own table
df <- tibble::tibble(
  !!TOP       := c(0,   26,  54,  86,  112, 150, 176, 214),
  !!BOTTOM    := c(26,  54,  86,  112, 150, 176, 214, 250),
  !!LITHOLOGY := c("Sandstone", "Shale", "Limestone", "Siltstone",
                   "Sandstone", "Conglomerate", "Shale", "Limestone"),
  !!FORMATION := c("Belly River Fm", "Wapiabi Fm", "Greenhorn Fm", "Viking Fm",
                   "Joli Fou Fm", "Cadomin Fm", "Nikanassin Fm", "Fernie Fm"),
  !!AGE       := c("Campanian", "Santonian", "Cenomanian", "Albian",
                   "Albian", "Aptian", "Tithonian", "Toarcian")
)

# Plot: reads only df and the constants above
layers <- df[complete.cases(df[, c(TOP, BOTTOM)]), ]
lith_levels <- unique(as.character(layers[[LITHOLOGY]]))
layers[[LITHOLOGY]] <- factor(layers[[LITHOLOGY]], levels = lith_levels)
LITH_COLORS <- setNames(rep_len(IMPRINT_PALETTE, length(lith_levels)), lith_levels)
layer_pattern <- rep_len(PATTERNS, length(lith_levels))[as.integer(layers[[LITHOLOGY]])]

# Sub-Cretaceous unconformity: the base of the conglomerate (Aptian over Tithonian).
UNCONFORMITY <- layers[[BOTTOM]][match(P_CLAST, layer_pattern)]

# --- Build the lithology patterns natively (line / dot / clast primitives) ---
# ggplot2 has no native fill-texture geom, so each rock type's standard symbol
# is composed from segments, points and open circles laid inside the layer box.
# Marks are only laid where they fit inside a layer: no marks for a thin one.
fit_seq <- function(from, to, by) if (to >= from) seq(from, to, by = by) else numeric(0)

seg_rows <- list(tibble(x = numeric(), xend = numeric(), y = numeric(), yend = numeric()))
dot_rows <- list(tibble(x = numeric(), y = numeric()))
clast_rows <- list(tibble(x = numeric(), y = numeric(), r = numeric()))

for (i in seq_len(nrow(layers))) {
    t <- layers[[TOP]][i]; b <- layers[[BOTTOM]][i]
    pat <- layer_pattern[i]

    if (pat == P_BRICK) {
        # Brick: full-width courses with staggered vertical joints.
        courses <- fit_seq(t + 7, b - 3, 9)
        seg_rows[[length(seg_rows) + 1]] <-
            tibble(x = 0.0, xend = 1.0, y = courses, yend = courses)
        for (j in seq_len(max(length(courses) - 1, 0))) {
            xv <- if (j %% 2 == 0) c(0.34, 0.67) else c(0.2, 0.5, 0.8)
            seg_rows[[length(seg_rows) + 1]] <-
                tibble(x = xv, xend = xv, y = courses[j], yend = courses[j + 1])
        }
    } else if (pat == P_LAMINAE) {
        # Continuous, closely spaced horizontal laminae.
        lines_y <- fit_seq(t + 4, b - 3, 4.5)
        seg_rows[[length(seg_rows) + 1]] <-
            tibble(x = 0.05, xend = 0.95, y = lines_y, yend = lines_y)
    } else if (pat == P_DASH) {
        # Broken (dashed) horizontal lines, staggered between rows.
        rows <- fit_seq(t + 4, b - 3, 5)
        for (j in seq_along(rows)) {
            xo <- if (j %% 2 == 0) 0.13 else 0
            xs <- seq(0.1 + xo, 0.82, by = 0.26)
            seg_rows[[length(seg_rows) + 1]] <-
                tibble(x = xs, xend = xs + 0.14, y = rows[j], yend = rows[j])
        }
    } else if (pat == P_STIPPLE) {
        # Stipple: regular dot grid, offset on alternate rows.
        rows <- fit_seq(t + 4, b - 3, 5.5)
        for (j in seq_along(rows)) {
            xo <- if (j %% 2 == 0) 0.065 else 0
            xs <- seq(0.1 + xo, 0.93, by = 0.13)
            dot_rows[[length(dot_rows) + 1]] <- tibble(x = xs, y = rep(rows[j], length(xs)))
        }
    } else if (pat == P_CLAST && b - t > 8) {
        # Scattered clasts as open circles of varying size.
        n <- max(8L, round((b - t) * 0.7))
        clast_rows[[length(clast_rows) + 1]] <- tibble(
            x = runif(n, 0.13, 0.87),
            y = runif(n, t + 4, b - 4),
            r = runif(n, 2.0, 5.5)
        )
    }
}
seg_df   <- bind_rows(seg_rows)
dot_df   <- bind_rows(dot_rows)
clast_df <- bind_rows(clast_rows)

# Wavy line marking the unconformity contact.
wave <- tibble(x = seq(0, 1, length.out = 160))
wave$y <- UNCONFORMITY + 1.8 * sin(wave$x * 2 * pi * 7)

# --- Plot -------------------------------------------------------------------
p <- ggplot() +
    geom_rect(data = layers,
              aes(xmin = 0, xmax = 1, ymin = .data[[TOP]], ymax = .data[[BOTTOM]],
                  fill = .data[[LITHOLOGY]]),
              color = NA, alpha = 0.62) +
    geom_segment(data = seg_df, aes(x = x, xend = xend, y = y, yend = yend),
                 color = INK, linewidth = 0.35) +
    geom_point(data = dot_df, aes(x = x, y = y), color = INK, size = 0.9) +
    geom_point(data = clast_df, aes(x = x, y = y, size = r),
               shape = 1, stroke = 0.5, color = INK) +
    scale_size_identity() +
    geom_rect(data = layers,
              aes(xmin = 0, xmax = 1, ymin = .data[[TOP]], ymax = .data[[BOTTOM]]),
              fill = NA, color = INK_SOFT, linewidth = 0.5) +
    geom_path(data = wave, aes(x = x, y = y), color = INK, linewidth = 0.9) +
    annotate("text", x = -0.12, y = UNCONFORMITY, label = "unconformity",
             hjust = 1, fontface = "italic", size = 2.8, color = INK_SOFT) +
    geom_text(data = layers,
              aes(x = 1.1, y = (.data[[TOP]] + .data[[BOTTOM]]) / 2 - 3.8, label = .data[[FORMATION]]),
              hjust = 0, fontface = "bold", size = 3.3, color = INK) +
    geom_text(data = layers,
              aes(x = 1.1, y = (.data[[TOP]] + .data[[BOTTOM]]) / 2 + 4.8, label = .data[[LITHOLOGY]]),
              hjust = 0, fontface = "italic", size = 2.9, color = INK_SOFT) +
    geom_text(data = layers,
              aes(x = -0.08, y = (.data[[TOP]] + .data[[BOTTOM]]) / 2, label = .data[[AGE]]),
              hjust = 1, size = 3.0, color = INK_SOFT) +
    scale_fill_manual(values = LITH_COLORS, name = "Lithology",
                      breaks = names(LITH_COLORS)) +
    scale_y_reverse(breaks = seq(0, max(layers[[BOTTOM]]), 25),
                    expand = expansion(mult = c(0.03, 0.03))) +
    coord_cartesian(xlim = c(-0.85, 2.0), clip = "off") +
    guides(fill = guide_legend(override.aes = list(alpha = 0.62))) +
    labs(title = "column-stratigraphic · r · ggplot2 · anyplot.ai",
         y = "Depth (m)", x = NULL) +
    theme_minimal(base_size = 9) +
    theme(
        plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
        panel.background   = element_rect(fill = PAGE_BG, color = NA),
        panel.grid         = element_blank(),
        axis.title.y       = element_text(color = INK, size = 11),
        axis.text.y        = element_text(color = INK_SOFT, size = 9),
        axis.title.x       = element_blank(),
        axis.text.x        = element_blank(),
        axis.ticks.x       = element_blank(),
        axis.ticks.y       = element_line(color = INK_SOFT, linewidth = 0.3),
        plot.title         = element_text(color = INK, size = 13, face = "bold",
                                          margin = margin(b = 10)),
        legend.position    = "right",
        legend.title       = element_text(color = INK, size = 11),
        legend.text        = element_text(color = INK_SOFT, size = 9),
        legend.background   = element_rect(fill = ELEVATED_BG, color = INK_SOFT,
                                          linewidth = 0.3),
        legend.key         = element_rect(fill = ELEVATED_BG, color = NA),
        plot.margin        = margin(t = 14, r = 16, b = 14, l = 16)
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
