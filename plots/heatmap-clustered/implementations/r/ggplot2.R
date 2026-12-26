#' anyplot.ai
#' heatmap-clustered: Clustered Heatmap
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-26

library(ggplot2)
library(ragg)

# --- Theme tokens ------------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
# Imprint diverging ramp for fields: the midpoint is the page color; the
# page-colored tile borders keep near-zero cells readable as a grid.
DIV_MID     <- PAGE_BG
# A missing cell is gray, never the color of a zero.
MISSING     <- if (THEME == "light") "#9A9992" else "#6B6A63"

# Imprint palette
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")
# The color scale owns the blue and the matte red, so the strip skips both.
STRIP_PALETTE <- IMPRINT_PALETTE[-c(3, 5)]

# Columns: set these to your table's column names
SHERD   <- "Sherd"                                  # role: y
ELEMENT <- "Element"                                # role: x
CONTENT <- "Element content (z-score per element)"  # role: value
CLAY    <- "Clay source"                            # role: row_group

# Data: replace this block with your own table, for example df <- read.csv("sherds.csv", check.names = FALSE)
set.seed(3)
clay_names <- c("River", "Marl", "Volcanic", "Hill")
element_names <- c("Calcium", "Magnesium", "Strontium", "Iron", "Titanium",
                   "Manganese", "Potassium", "Aluminium", "Barium", "Sodium",
                   "Silicon", "Zirconium")
n_sherd   <- 24
n_element <- length(element_names)
sherd_clay <- sample(rep(clay_names, times = c(7, 6, 5, 6)))
sherd_names <- sprintf("Sherd %02d", seq_len(n_sherd))

# Each clay source has its own chemical profile; a graded position along the
# source's spread vector makes sherds of one clay similar but not identical.
clay_profile <- matrix(rnorm(length(clay_names) * n_element, sd = 1.2),
                       nrow = length(clay_names))
clay_spread  <- matrix(rnorm(length(clay_names) * n_element, sd = 0.6),
                       nrow = length(clay_names))
position  <- runif(n_sherd, -1, 1)
which_src <- match(sherd_clay, clay_names)
raw <- clay_profile[which_src, ] + position * clay_spread[which_src, ] +
  matrix(rnorm(n_sherd * n_element, sd = 0.45), nrow = n_sherd)
z <- scale(raw)  # per element, over all sherds: mean 0, sd 1

df <- tibble::tibble(
  !!SHERD   := rep(sherd_names, times = n_element),
  !!ELEMENT := rep(element_names, each = n_sherd),
  !!CONTENT := as.vector(z),
  !!CLAY    := rep(sherd_clay, times = n_element)
)

# Plot: reads only df and the constants above
sherds   <- unique(df[[SHERD]])
elements <- unique(df[[ELEMENT]])
n_rows   <- length(sherds)
n_cols   <- length(elements)

mat <- matrix(NA_real_, nrow = n_rows, ncol = n_cols, dimnames = list(sherds, elements))
mat[cbind(match(df[[SHERD]], sherds), match(df[[ELEMENT]], elements))] <- df[[CONTENT]]
sherd_group <- df[[CLAY]][match(sherds, df[[SHERD]])]
groups      <- unique(sherd_group)

# The clustering sees a missing cell as its element's mean; the drawing keeps it missing.
filled <- mat
gap    <- which(is.na(filled), arr.ind = TRUE)
filled[gap] <- colMeans(mat, na.rm = TRUE)[gap[, 2]]

# --- Hierarchical clustering (Ward's linkage) --------------------------------
row_hc <- hclust(dist(filled), method = "ward.D2")
col_hc <- hclust(dist(t(filled)), method = "ward.D2")

# Leaf order sets the grid position along each axis; the first row leaf sits on top.
row_rank <- integer(n_rows)
row_rank[row_hc$order] <- seq_len(n_rows)
row_leaf_y <- n_rows - row_rank + 1

col_rank <- integer(n_cols)
col_rank[col_hc$order] <- seq_len(n_cols)
col_leaf_x <- col_rank

# --- Heatmap tile data (one row per cell, positions from the clustering) -----
tile_df <- df
tile_df$x <- col_leaf_x[match(df[[ELEMENT]], elements)]
tile_df$y <- row_leaf_y[match(df[[SHERD]], sherds)]
tile_df$value <- df[[CONTENT]]

x_axis_labels <- elements[col_hc$order]
y_axis_labels <- sherds[rev(row_hc$order)]

# --- Row strip (clay source): touches the matrix on one side, the row tree on the other
ROW_ANN_THICK <- 0.6
ROW_ANN_X     <- 0.5 - ROW_ANN_THICK / 2
strip_colors  <- setNames(STRIP_PALETTE[seq_along(groups)], groups)
row_ann_df <- data.frame(y = row_leaf_y, group = factor(sherd_group, levels = groups))

# --- Row dendrogram: rotated (height -> x, leaf position -> y) ---------------
# Leaves touch the left edge of the strip; the root extends left.
ROW_LEAF_X     <- ROW_ANN_X - ROW_ANN_THICK / 2
row_dend_width <- 3.5
row_h_scale    <- row_dend_width / max(row_hc$height)

row_node_y <- numeric(n_rows - 1)
row_dend   <- vector("list", n_rows - 1)
for (k in seq_len(n_rows - 1)) {
  lft <- row_hc$merge[k, 1]
  rgt <- row_hc$merge[k, 2]
  yl  <- if (lft < 0) row_leaf_y[-lft] else row_node_y[lft]
  yr  <- if (rgt < 0) row_leaf_y[-rgt] else row_node_y[rgt]
  hl  <- if (lft < 0) 0 else row_hc$height[lft]
  hr  <- if (rgt < 0) 0 else row_hc$height[rgt]
  Hk  <- row_hc$height[k]
  row_node_y[k] <- (yl + yr) / 2
  row_dend[[k]] <- data.frame(h = c(hl, Hk, hr), hend = Hk, y = c(yl, yl, yr), yend = c(yl, yr, yr))
}
row_dend_df <- do.call(rbind, row_dend)
row_dend_df$x    <- ROW_LEAF_X - row_dend_df$h * row_h_scale
row_dend_df$xend <- ROW_LEAF_X - row_dend_df$hend * row_h_scale

# --- Column dendrogram: leaves touch the top edge of the matrix --------------
COL_LEAF_Y      <- n_rows + 0.5
col_dend_height <- 4.5
col_h_scale     <- col_dend_height / max(col_hc$height)

col_node_x <- numeric(n_cols - 1)
col_dend   <- vector("list", n_cols - 1)
for (k in seq_len(n_cols - 1)) {
  lft <- col_hc$merge[k, 1]
  rgt <- col_hc$merge[k, 2]
  xl  <- if (lft < 0) col_leaf_x[-lft] else col_node_x[lft]
  xr  <- if (rgt < 0) col_leaf_x[-rgt] else col_node_x[rgt]
  hl  <- if (lft < 0) 0 else col_hc$height[lft]
  hr  <- if (rgt < 0) 0 else col_hc$height[rgt]
  Hk  <- col_hc$height[k]
  col_node_x[k] <- (xl + xr) / 2
  col_dend[[k]] <- data.frame(x = c(xl, xl, xr), xend = c(xl, xr, xr), h = c(hl, Hk, hr), hend = Hk)
}
col_dend_df <- do.call(rbind, col_dend)
col_dend_df$y    <- COL_LEAF_Y + col_dend_df$h * col_h_scale
col_dend_df$yend <- COL_LEAF_Y + col_dend_df$hend * col_h_scale

max_abs <- max(abs(range(df[[CONTENT]], na.rm = TRUE)))
plot_title    <- "heatmap-clustered · r · ggplot2 · anyplot.ai"
plot_subtitle <- "Invented element contents of pottery sherds, Ward's-linkage clustering on both axes"

# --- Plot ---------------------------------------------------------------------
p <- ggplot() +
  geom_tile(
    data = tile_df, aes(x = x, y = y, fill = value),
    color = PAGE_BG, linewidth = 0.5
  ) +
  geom_tile(
    data = row_ann_df, aes(x = ROW_ANN_X, y = y, fill = I(strip_colors[as.character(group)])),
    color = PAGE_BG, linewidth = 0.5, width = ROW_ANN_THICK
  ) +
  # Legend carrier for the strip: a layer with no rows left to draw, only its key.
  geom_point(
    data = data.frame(x = NA_real_, y = NA_real_, group = factor(groups, levels = groups)),
    aes(x = x, y = y, color = group), shape = 15, size = 4, na.rm = TRUE, show.legend = TRUE
  ) +
  geom_segment(
    data = row_dend_df, aes(x = x, xend = xend, y = y, yend = yend),
    color = INK_SOFT, linewidth = 0.3, lineend = "square"
  ) +
  geom_segment(
    data = col_dend_df, aes(x = x, xend = xend, y = y, yend = yend),
    color = INK_SOFT, linewidth = 0.3, lineend = "square"
  ) +
  scale_fill_gradient2(
    low = "#AE3030", mid = DIV_MID, high = "#4467A3", na.value = MISSING,
    midpoint = 0, limits = c(-max_abs, max_abs), name = CONTENT,
    breaks = seq(-floor(max_abs), floor(max_abs), by = 1),
    guide = guide_colourbar(order = 1, title.position = "top")
  ) +
  scale_color_manual(values = strip_colors, name = CLAY, guide = guide_legend(order = 2, title.position = "top", nrow = 2)) +
  scale_x_continuous(breaks = seq_len(n_cols), labels = x_axis_labels,
                     expand = expansion(mult = 0.03)) +
  scale_y_continuous(breaks = seq_len(n_rows), labels = y_axis_labels,
                     position = "right", expand = expansion(mult = 0.02)) +
  labs(title = plot_title, subtitle = plot_subtitle, x = NULL, y = NULL) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid        = element_blank(),
    axis.ticks        = element_blank(),
    axis.text.x       = element_text(color = INK_SOFT, size = 8, angle = 45, hjust = 1),
    axis.text.y       = element_text(color = INK_SOFT, size = 7),
    plot.title        = element_text(color = INK, size = 12, face = "bold",
                                     margin = margin(b = 4)),
    plot.subtitle     = element_text(color = INK_SOFT, size = 8,
                                     margin = margin(b = 8)),
    legend.background = element_rect(fill = NA, color = NA),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.title      = element_text(color = INK, size = 9),
    legend.position   = "bottom",
    legend.box        = "horizontal",
    legend.key.width  = unit(0.3, "in"),
    legend.key.height = unit(0.2, "in"),
    legend.box.just   = "top",
    plot.margin       = margin(20, 30, 20, 20)
  )

# --- Save (square canvas: 2400x2400 px = 6in x 6in @ 400 dpi) ---------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)
