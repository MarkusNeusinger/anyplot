#' anyplot.ai
#' tree-phylogenetic: Phylogenetic Tree Diagram
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 83/100 | Updated: 2026-12-06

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
# estimates). Ultrametric time tree: every tip sits at the present (age 0);
# internal-node x is its divergence age. Plotted as x = -age so tips align at
# x = 0 and the tree grows leftward into the past, with species labels
# readable to the right of the tips.
tips <- tibble::tibble(
  label = c("Human", "Chimpanzee", "Gorilla", "Orangutan",
            "Gibbon", "Rhesus Macaque", "Common Marmoset"),
  y     = c(7, 6, 5, 4, 3, 2, 1),
  clade = c("Great apes (Hominidae)", "Great apes (Hominidae)",
            "Great apes (Hominidae)", "Great apes (Hominidae)",
            "Other primates", "Other primates", "Other primates")
) %>%
  mutate(x = 0)

# Internal nodes: age = divergence time (Mya), y = midpoint of children
nodes <- tibble::tibble(
  node  = c("human_chimp", "homini", "hominid", "hominoid", "catarrhini"),
  age   = c(6, 8, 15, 18, 29),
  y     = c((7 + 6) / 2, ((7 + 6) / 2 + 5) / 2,
            (((7 + 6) / 2 + 5) / 2 + 4) / 2,
            ((((7 + 6) / 2 + 5) / 2 + 4) / 2 + 3) / 2,
            (((((7 + 6) / 2 + 5) / 2 + 4) / 2 + 3) / 2 + 2) / 2)
) %>%
  mutate(x = -age)
root_age <- 43
root_y   <- (nodes$y[nodes$node == "catarrhini"] + 1) / 2

# Horizontal branches: x = ancestor age, xend = descendant age, at descendant y
branches <- tibble::tibble(
  x     = c(nodes$x[nodes$node == "human_chimp"],
            nodes$x[nodes$node == "human_chimp"],
            nodes$x[nodes$node == "homini"],
            nodes$x[nodes$node == "homini"],
            nodes$x[nodes$node == "hominid"],
            nodes$x[nodes$node == "hominid"],
            nodes$x[nodes$node == "hominoid"],
            nodes$x[nodes$node == "hominoid"],
            nodes$x[nodes$node == "catarrhini"],
            nodes$x[nodes$node == "catarrhini"],
            -root_age,
            -root_age),
  xend  = c(0, 0,
            nodes$x[nodes$node == "human_chimp"],
            0,
            nodes$x[nodes$node == "homini"],
            0,
            nodes$x[nodes$node == "hominid"],
            0,
            nodes$x[nodes$node == "hominoid"],
            0,
            nodes$x[nodes$node == "catarrhini"],
            0),
  y     = c(7, 6,
            nodes$y[nodes$node == "human_chimp"],
            5,
            nodes$y[nodes$node == "homini"],
            4,
            nodes$y[nodes$node == "hominid"],
            3,
            nodes$y[nodes$node == "hominoid"],
            2,
            nodes$y[nodes$node == "catarrhini"],
            1),
  clade = c("Great apes (Hominidae)", "Great apes (Hominidae)",
            "Great apes (Hominidae)",
            "Great apes (Hominidae)",
            "Great apes (Hominidae)",
            "Great apes (Hominidae)",
            "Great apes (Hominidae)",
            "Other primates",
            "Other primates",
            "Other primates",
            "Other primates",
            "Other primates")
) %>%
  mutate(yend = y)

# Vertical connectors at each internal node, spanning its two children
connectors <- tibble::tibble(
  x     = c(nodes$x[nodes$node == "human_chimp"],
            nodes$x[nodes$node == "homini"],
            nodes$x[nodes$node == "hominid"],
            nodes$x[nodes$node == "hominoid"],
            nodes$x[nodes$node == "catarrhini"],
            -root_age),
  y     = c(6, 5, 4, 3, 2, 1),
  yend  = c(7,
            nodes$y[nodes$node == "human_chimp"],
            nodes$y[nodes$node == "homini"],
            nodes$y[nodes$node == "hominid"],
            nodes$y[nodes$node == "hominoid"],
            nodes$y[nodes$node == "catarrhini"]),
  clade = c("Great apes (Hominidae)", "Great apes (Hominidae)",
            "Great apes (Hominidae)", "Other primates", "Other primates",
            "Other primates")
) %>%
  mutate(xend = x)

branch_lines <- bind_rows(branches, connectors)
df <- branch_lines |>
  left_join(select(tips, label, y), by = join_by(yend == y)) |>
  mutate(label = ifelse(xend == 0 & x != xend, label, NA_character_)) |>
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
