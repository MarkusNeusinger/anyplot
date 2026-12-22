#' anyplot.ai
#' tree-classification: Fitted Classification Tree Diagram with Split Rules
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 87/100 | Created: 2026-12-22

library(ggplot2)
library(dplyr)
library(rpart)
library(palmerpenguins)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint palette: one hue per predicted class, in the data's order
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
LEAF_WIDTH  <- 0.9   # box width of a leaf, in leaf-slot units
INNER_WIDTH <- 1.8   # inner nodes span at least two leaf slots, so their boxes can be wider
BOX_HEIGHT  <- 0.62  # box height, in tree-level units
YES_BRANCH  <- "yes" # the branch answer drawn on the left

# Columns: set these to your table's column names
NODE_ID     <- "Node"             # role: node_id
PARENT_ID   <- "Parent"           # role: parent_id
BRANCH      <- "Branch"           # role: branch
SPLIT_RULE  <- "Split rule"       # role: split_rule
N_SAMPLES   <- "Samples"          # role: n_samples
PREDICTION  <- "Predicted class"  # role: prediction
CLASS_SHARE <- "Class share"      # role: class_share

# Data: replace this block with your own node table, for example df <- read.csv("tree.csv", check.names = FALSE)
penguin_obs <- na.omit(penguins[, c("species", "bill_length_mm", "bill_depth_mm",
                                    "flipper_length_mm", "body_mass_g")])
fit <- rpart(species ~ ., data = penguin_obs, method = "class",
             parms = list(split = "gini"),
             control = rpart.control(maxdepth = 3, cp = 0, minsplit = 10))
node_num <- as.integer(rownames(fit$frame))
condition <- sub("\\s*(<|>=)\\s*", " \\1 ", labels(fit))  # rpart labels each node by the rule that leads into it
n_class <- nlevels(penguin_obs$species)
class_probs <- fit$frame$yval2[, (n_class + 2):(2 * n_class + 1), drop = FALSE]
df <- tibble::tibble(
  !!NODE_ID     := paste0("n", node_num),
  !!PARENT_ID   := ifelse(node_num == 1, "", paste0("n", node_num %/% 2)),
  !!BRANCH      := ifelse(node_num == 1, "", ifelse(node_num %% 2 == 0, "yes", "no")),
  !!SPLIT_RULE  := ifelse(fit$frame$var == "<leaf>", "", condition[match(2 * node_num, node_num)]),
  !!N_SAMPLES   := fit$frame$n,
  !!PREDICTION  := levels(penguin_obs$species)[fit$frame$yval],
  !!CLASS_SHARE := apply(class_probs, 1, max)
)

# Plot: reads only df and the constants above
# Tree layout: each node's path from the root ("0" = yes, "1" = no) gives its depth and order
parent_ids <- coalesce(as.character(df[[PARENT_ID]]), "")
is_root <- !(parent_ids %in% df[[NODE_ID]])
# Siblings are ordered yes first, then in table order; the rank is the node's path digit
sibling_order <- order(parent_ids, !(df[[BRANCH]] %in% YES_BRANCH), seq_len(nrow(df)))
sibling_rank <- integer(nrow(df))
sibling_rank[sibling_order] <- ave(seq_along(sibling_order), parent_ids[sibling_order], FUN = seq_along) - 1
path <- ifelse(is_root, "", NA_character_)
repeat {
  pending <- which(is.na(path))
  parent_path <- path[match(parent_ids[pending], df[[NODE_ID]])]
  ready <- !is.na(parent_path)
  if (!any(ready)) break
  path[pending[ready]] <- paste0(parent_path[ready], sibling_rank[pending[ready]])
}

# Layout columns start with a dot, so they never clash with the table's own column names
nodes <- df |>
  mutate(
    .path    = path,
    .is_leaf = !(.data[[NODE_ID]] %in% parent_ids),
    .depth   = nchar(.path)
  ) |>
  filter(!is.na(.path))

leaf_paths <- sort(nodes$.path[nodes$.is_leaf], method = "radix")
nodes <- nodes |>
  mutate(
    .x = sapply(.path, \(p) mean(range(which(startsWith(leaf_paths, p))))),
    .y = -.depth,
    .half_w = ifelse(.is_leaf, LEAF_WIDTH, INNER_WIDTH) / 2,
    .headline = ifelse(.is_leaf, as.character(.data[[PREDICTION]]), .data[[SPLIT_RULE]]),
    .detail = ifelse(
      .is_leaf,
      sprintf("n = %s · share %.2f", .data[[N_SAMPLES]], .data[[CLASS_SHARE]]),
      sprintf("%s · share %.2f\nn = %s", .data[[PREDICTION]], .data[[CLASS_SHARE]], .data[[N_SAMPLES]])
    ),
    !!PREDICTION := factor(.data[[PREDICTION]], levels = unique(.data[[PREDICTION]]))
  )

edges <- nodes |>
  filter(.depth > 0) |>
  mutate(
    .parent_row = match(.data[[PARENT_ID]], nodes[[NODE_ID]]),
    .x_from = nodes$.x[.parent_row],
    .y_from = nodes$.y[.parent_row] - BOX_HEIGHT / 2,
    .y_to   = .y + BOX_HEIGHT / 2,
    .branch_label = as.character(.data[[BRANCH]])
  )

n_leaves <- length(leaf_paths)
max_depth <- max(nodes$.depth)
plot_title <- "Penguin Species Rules · tree-classification · r · ggplot2 · anyplot.ai"

p <- ggplot(nodes) +
  geom_segment(
    data = edges,
    aes(x = .x_from, y = .y_from, xend = .x, yend = .y_to),
    color = INK_SOFT, linewidth = 0.6
  ) +
  geom_label(
    data = edges,
    aes(x = (.x_from + .x) / 2, y = (.y_from + .y_to) / 2, label = .branch_label),
    fill = PAGE_BG, color = INK_SOFT, linewidth = 0, size = 2.9, fontface = "italic",
    label.padding = unit(0.12, "lines")
  ) +
  geom_rect(
    aes(xmin = .x - .half_w, xmax = .x + .half_w,
        ymin = .y - BOX_HEIGHT / 2, ymax = .y + BOX_HEIGHT / 2,
        fill = .data[[PREDICTION]], alpha = .data[[CLASS_SHARE]]),
    color = NA
  ) +
  geom_rect(
    aes(xmin = .x - .half_w, xmax = .x + .half_w,
        ymin = .y - BOX_HEIGHT / 2, ymax = .y + BOX_HEIGHT / 2,
        color = .data[[PREDICTION]]),
    fill = NA, linewidth = 0.7, show.legend = FALSE
  ) +
  geom_text(
    aes(x = .x, y = .y + 0.14, label = .headline),
    color = INK, size = 3.2, fontface = "bold"
  ) +
  geom_text(
    aes(x = .x, y = .y - 0.1, label = .detail),
    color = INK, size = 2.8, lineheight = 0.95
  ) +
  scale_fill_manual(values = IMPRINT_PALETTE, name = PREDICTION) +
  scale_color_manual(values = IMPRINT_PALETTE) +
  scale_alpha_continuous(range = c(0.12, 0.6), name = CLASS_SHARE,
                         labels = scales::label_number(accuracy = 0.01)) +
  scale_x_continuous(limits = c(1 - INNER_WIDTH / 2, n_leaves + INNER_WIDTH / 2), expand = c(0, 0)) +
  scale_y_continuous(limits = c(-max_depth - BOX_HEIGHT / 2 - 0.05, BOX_HEIGHT / 2 + 0.05), expand = c(0, 0)) +
  guides(
    fill  = guide_legend(order = 1, override.aes = list(alpha = 0.6)),
    alpha = guide_legend(order = 2, override.aes = list(fill = INK_SOFT))
  ) +
  labs(title = plot_title) +
  theme_void(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    plot.title        = element_text(color = INK, size = round(12 * 67 / nchar(plot_title)),
                                     hjust = 0.5, margin = margin(b = 10)),
    legend.position   = "bottom",
    legend.background = element_rect(fill = ELEVATED_BG, color = NA),
    legend.margin     = margin(5, 10, 5, 10),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.title      = element_text(color = INK, size = 10),
    legend.key.size   = unit(0.45, "cm"),
    legend.spacing.x  = unit(0.25, "cm"),
    plot.margin       = margin(14, 20, 12, 20)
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
