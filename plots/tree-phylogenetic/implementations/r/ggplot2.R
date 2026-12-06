#' anyplot.ai
#' tree-phylogenetic: Phylogenetic Tree Diagram
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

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
# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")
BRAND       <- IMPRINT_PALETTE[1]

# Columns: set these to your table's column names
X_ANCESTOR   <- "Ancestor time"            # role: extra
X_DESCENDANT <- "Descendant time"          # role: extra
Y_ANCESTOR   <- "Ancestor row"             # role: extra
Y_DESCENDANT <- "Descendant row"           # role: extra
CLADE        <- "Clade"                    # role: extra
SPECIES      <- "Species"                  # role: extra

# Data: replace this block with your own table of branch segments, for example df <- read.csv("tree_segments.csv", check.names = FALSE)
set.seed(42)
# Primate phylogeny with divergence times (millions of years ago, mtDNA-based
# estimates). Ultrametric time tree: every tip sits at the present (age 0).
# Plotted as x = -age so tips align at x = 0 and the tree grows leftward into
# the past, with species labels readable to the right of the tips.
HOMINIDAE <- "Great apes (Hominidae)"
OTHER     <- "Other primates"

# Edge table: one row per branch, listed child -> parent
edges <- tibble::tibble(
  child  = c("Human", "Chimpanzee", "Gorilla", "Orangutan", "Gibbon",
             "Rhesus Macaque", "Common Marmoset",
             "human_chimp", "homini", "hominid", "hominoid", "catarrhini"),
  parent = c("human_chimp", "human_chimp", "homini", "hominid", "hominoid",
             "catarrhini", "root",
             "homini", "hominid", "hominoid", "catarrhini", "root")
)
# Node table: divergence age (Mya), clade, and tip row (internal rows derive below)
nodes <- tibble::tibble(
  node  = c("Human", "Chimpanzee", "Gorilla", "Orangutan", "Gibbon",
            "Rhesus Macaque", "Common Marmoset",
            "human_chimp", "homini", "hominid", "hominoid", "catarrhini", "root"),
  age   = c(0, 0, 0, 0, 0, 0, 0, 6, 8, 15, 18, 29, 43),
  clade = c(rep(HOMINIDAE, 4), rep(OTHER, 3), rep(HOMINIDAE, 3), rep(OTHER, 3)),
  y     = c(7, 6, 5, 4, 3, 2, 1, rep(NA_real_, 6))
)
# An internal node sits at the midpoint of its two children, oldest last
for (i in which(is.na(nodes$y))) {
  kids <- nodes$y[match(edges$child[edges$parent == nodes$node[i]], nodes$node)]
  nodes$y[i] <- mean(kids)
}

edge_rows <- edges |>
  mutate(c_i = match(child, nodes$node), p_i = match(parent, nodes$node))
# Horizontal branch: from the parent's age to the child's age, at the child's row
branches <- tibble::tibble(
  x = -nodes$age[edge_rows$p_i], xend = -nodes$age[edge_rows$c_i],
  y = nodes$y[edge_rows$c_i], yend = nodes$y[edge_rows$c_i],
  clade = nodes$clade[edge_rows$c_i],
  label = ifelse(nodes$age[edge_rows$c_i] == 0, edges$child, NA_character_)
)
# Vertical connector at each internal node, spanning its two children
connectors <- edge_rows |>
  summarise(y = min(nodes$y[c_i]), yend = max(nodes$y[c_i]), .by = p_i) |>
  mutate(x = -nodes$age[p_i], xend = x, clade = nodes$clade[p_i], label = NA_character_)

df <- bind_rows(branches, connectors) |>
  select(x, xend, y, yend, clade, label)
names(df) <- c(X_ANCESTOR, X_DESCENDANT, Y_ANCESTOR, Y_DESCENDANT, CLADE, SPECIES)

# Plot: reads only df and the constants above
tip_marks <- df |> filter(!is.na(.data[[SPECIES]]))
x_range   <- range(c(df[[X_ANCESTOR]], df[[X_DESCENDANT]]))
y_range   <- range(c(df[[Y_ANCESTOR]], df[[Y_DESCENDANT]]))
clades    <- unique(df[[CLADE]])
clade_colors <- setNames(c(BRAND, INK_MUTED), clades)

p <- ggplot() +
  geom_segment(
    data = df,
    aes(x = .data[[X_ANCESTOR]], xend = .data[[X_DESCENDANT]],
        y = .data[[Y_ANCESTOR]], yend = .data[[Y_DESCENDANT]], color = .data[[CLADE]]),
    linewidth = 1.4, lineend = "round"
  ) +
  geom_point(data = tip_marks,
             aes(x = .data[[X_DESCENDANT]], y = .data[[Y_DESCENDANT]], color = .data[[CLADE]]),
             size = 3.4) +
  geom_text(
    data = tip_marks,
    aes(x = .data[[X_DESCENDANT]], y = .data[[Y_DESCENDANT]],
        label = .data[[SPECIES]], color = .data[[CLADE]]),
    hjust = 0, nudge_x = diff(x_range) * 0.017, size = 3.5, fontface = "italic",
    show.legend = FALSE
  ) +
  scale_color_manual(values = clade_colors) +
  scale_x_continuous(
    breaks = \(lim) seq(ceiling(lim[1] / 10) * 10, max(df[[X_DESCENDANT]]), by = 10),
    labels = \(b) abs(b),
    limits = c(x_range[1] - 2, x_range[2] + diff(x_range) * 0.3)
  ) +
  scale_y_continuous(limits = c(y_range[1] - 0.7, y_range[2] + 0.7)) +
  labs(
    title = "Primate Phylogeny · tree-phylogenetic · r · ggplot2 · anyplot.ai",
    x = "Divergence time (millions of years ago)",
    color = CLADE
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background     = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background    = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.x  = element_line(color = GRID, linewidth = 0.3),
    panel.grid.minor.x  = element_blank(),
    panel.grid.major.y  = element_blank(),
    panel.grid.minor.y  = element_blank(),
    axis.title.x        = element_text(color = INK, size = 10),
    axis.title.y        = element_blank(),
    axis.text.x         = element_text(color = INK_SOFT, size = 8),
    axis.text.y         = element_blank(),
    axis.ticks          = element_blank(),
    plot.title          = element_text(color = INK, size = 12),
    legend.position     = "bottom",
    legend.title        = element_text(color = INK, size = 10),
    legend.text         = element_text(color = INK_SOFT, size = 8),
    legend.background   = element_rect(fill = PAGE_BG, color = NA),
    legend.key          = element_rect(fill = PAGE_BG, color = NA),
    plot.margin         = margin(t = 10, r = 20, b = 5, l = 5)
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
