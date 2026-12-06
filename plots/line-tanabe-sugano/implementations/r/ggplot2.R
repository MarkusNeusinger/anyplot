#' anyplot.ai
#' line-tanabe-sugano: Tanabe-Sugano Diagram for Crystal Field Theory
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(tidyr)
library(scales)
library(ragg)

# --- Theme tokens -----------------------------------------------------------
THEME    <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG  <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK      <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint palette: position 1 (brand green) carries the spin-allowed terms,
# position 2 (lavender) the spin-forbidden ones.
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
ALLOWED_LABEL   <- "Spin-allowed (triplet)"
FORBIDDEN_LABEL <- "Spin-forbidden (singlet)"

# Columns: set these to your table's column names
DELTA_OVER_B <- "Delta_o/B"       # role: delta_over_b
TERM         <- "Term"            # role: term
ENERGY       <- "Term energy E/B" # role: energy_over_b
SPIN_ALLOWED <- "Spin allowed"    # role: spin_allowed

# Data: replace this block with your own table, for example df <- read.csv("terms.csv", check.names = FALSE)
# Octahedral d2 term energies (V3+, C/B = 4.42). Energies are in units of the
# Racah parameter B, the centroid A dropped. A term symbol that occurs in two
# strong-field configurations gets a 2x2 secular block whose off-diagonal
# element mixes them; both roots are real term energies, and because the
# mixing never vanishes the two roots approach without crossing.
C_B <- 4.42
# Upper edge of the plotted E/B range; the upper roots 1Eg(G) and 1A1g(S) leave
# it at moderate field strength, so only their part inside the range is kept.
Y_LIMIT <- 80
field_strength <- seq(0, 40, length.out = 321)

blocks <- tibble::tribble(
    ~lower_term, ~upper_term, ~e11,         ~e22_0,      ~e22_slope, ~e12,
    "3T1g(F)",   "3T1g(P)",   -5,           4,           1,          6,
    "1T2g(D)",   "1T2g(G)",   1 + 2 * C_B,  2 * C_B,     1,          2 * sqrt(3),
    "1Eg(D)",    "1Eg(G)",    1 + 2 * C_B,  2 * C_B,     2,          2 * sqrt(3),
    "1A1g(G)",   "1A1g(S)",   10 + 5 * C_B, 8 + 4 * C_B, 2,          sqrt(6) * (2 + C_B)
)

roots <- expand_grid(blocks, delta_over_b = field_strength) |>
    mutate(
        e22    = e22_0 + e22_slope * delta_over_b,
        centre = (e11 + e22) / 2,
        split  = sqrt(((e11 - e22) / 2)^2 + e12^2)
    )

# Terms carried by a single strong-field configuration need no block: their
# energy is linear in the field strength.
singles <- expand_grid(
    tibble::tribble(
        ~term,     ~e0,         ~slope,
        "3T2g",    -8,          1,
        "3A2g",    -8,          2,
        "1T1g(G)", 4 + 2 * C_B, 1
    ),
    delta_over_b = field_strength
)

ground_term <- "3T1g(F)"
df <- bind_rows(
    transmute(roots, delta_over_b, term = lower_term, energy = centre - split),
    transmute(roots, delta_over_b, term = upper_term, energy = centre + split),
    transmute(singles, delta_over_b, term, energy = e0 + slope * delta_over_b)
) |>
    group_by(delta_over_b) |>
    mutate(energy_over_b = energy - energy[term == ground_term]) |>
    ungroup() |>
    filter(energy_over_b <= Y_LIMIT) |>
    transmute(
        !!DELTA_OVER_B := delta_over_b,
        !!TERM         := term,
        !!ENERGY       := energy_over_b,
        !!SPIN_ALLOWED := substr(term, 1, 1) == substr(ground_term, 1, 1)
    )

# Plot: reads only df and the constants above
df <- df |>
    mutate(
        .spin = if_else(.data[[SPIN_ALLOWED]], ALLOWED_LABEL, FORBIDDEN_LABEL),
        .spin = factor(.spin, levels = c(ALLOWED_LABEL, FORBIDDEN_LABEL))
    )
spin_colors <- setNames(IMPRINT_PALETTE, c(ALLOWED_LABEL, FORBIDDEN_LABEL))[1:2]

# Term symbols as plotmath, so the multiplicity is a true superscript and the
# Mulliken index and the g parity are true subscripts. "3T1g(F)" becomes
# ''^3*T[1*g]*'(F)'.
term_plotmath <- function(term) {
    parts <- regmatches(term, regexec("^(\\d)([A-Z])(\\d?)(g)(\\(.\\))?$", term))[[1]]
    index <- if (nzchar(parts[4])) paste0("[", parts[4], "*", parts[5], "]") else paste0("[", parts[5], "]")
    origin <- if (nzchar(parts[6])) paste0("*'", parts[6], "'") else ""
    paste0("''^", parts[2], "*", parts[3], index, origin)
}

# Direct labels at the last plotted point of every curve: the right edge for
# most, the top edge for the curves that leave the range. Labels at the right
# edge closer than one text height are pushed apart upward (the curves
# themselves stay at their values).
label_gap <- 0.04 * Y_LIMIT
curve_labels <- df |>
    group_by(.data[[TERM]]) |>
    slice_max(.data[[DELTA_OVER_B]], n = 1) |>
    ungroup() |>
    arrange(.data[[ENERGY]]) |>
    mutate(
        symbol  = vapply(.data[[TERM]], term_plotmath, character(1)),
        label_y = .data[[ENERGY]]
    )
at_edge <- which(curve_labels[[DELTA_OVER_B]] == max(df[[DELTA_OVER_B]]))
for (i in seq_along(at_edge)[-1]) {
    curve_labels$label_y[at_edge[i]] <- max(curve_labels$label_y[at_edge[i]],
                                            curve_labels$label_y[at_edge[i - 1]] + label_gap)
}

# Plot
x_max <- max(df[[DELTA_OVER_B]])
y_max <- Y_LIMIT
p <- ggplot(df, aes(.data[[DELTA_OVER_B]], .data[[ENERGY]], group = .data[[TERM]],
                    color = .spin, linetype = .spin, linewidth = .spin)) +
    geom_line(lineend = "round") +
    geom_text(
        data = curve_labels,
        aes(x = .data[[DELTA_OVER_B]] + 0.018 * x_max, y = label_y, label = symbol, color = .spin),
        parse = TRUE, hjust = 0, size = 4.1,
        inherit.aes = FALSE, show.legend = FALSE
    ) +
    scale_color_manual(values = spin_colors) +
    scale_linetype_manual(values = c("solid", "longdash") |>
                              setNames(c(ALLOWED_LABEL, FORBIDDEN_LABEL))) +
    scale_linewidth_manual(values = c(1.4, 0.8) |>
                               setNames(c(ALLOWED_LABEL, FORBIDDEN_LABEL))) +
    scale_x_continuous(breaks = scales::breaks_width(5), expand = expansion(mult = 0)) +
    scale_y_continuous(breaks = scales::breaks_width(10), expand = expansion(mult = 0.015)) +
    coord_cartesian(xlim = c(0, x_max), ylim = c(0, y_max), clip = "off") +
    labs(
        title    = "line-tanabe-sugano · r · ggplot2 · anyplot.ai",
        subtitle = bquote(d^2 * " octahedral field, V"^"3+" * ", C/B = " * .(C_B)),
        x        = expression("Ligand-field strength " * Delta[~o] * "/B"),
        y        = ENERGY
    ) +
    theme_minimal(base_size = 8) +
    theme(
        plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
        panel.background  = element_rect(fill = PAGE_BG, color = NA),
        panel.grid.major  = element_line(color = alpha(INK, 0.15), linewidth = 0.25),
        panel.grid.minor  = element_blank(),
        axis.line         = element_line(color = INK_SOFT, linewidth = 0.35),
        axis.ticks        = element_blank(),
        axis.title        = element_text(color = INK, size = 10),
        axis.title.x      = element_text(margin = margin(t = 6)),
        axis.text         = element_text(color = INK_SOFT, size = 8),
        plot.title        = element_text(color = INK, size = 12, face = "bold"),
        plot.subtitle     = element_text(color = INK_SOFT, size = 9,
                                         margin = margin(b = 10)),
        legend.position   = "bottom",
        legend.title      = element_blank(),
        legend.text       = element_text(color = INK_SOFT, size = 8),
        legend.key        = element_blank(),
        legend.key.width  = unit(1.2, "cm"),
        legend.background = element_blank(),
        legend.box.spacing = unit(0.25, "cm"),
        plot.margin       = margin(t = 10, r = 66,b = 6, l = 20)
    )

# --- Save -------------------------------------------------------------------
ggsave(
    filename = sprintf("plot-%s.png", THEME),
    plot     = p,
    device   = ragg::agg_png,
    width    = 6,
    height   = 6,
    units    = "in",
    dpi      = 400,
    bg       = PAGE_BG
)
