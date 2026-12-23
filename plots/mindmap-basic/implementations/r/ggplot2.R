#' anyplot.ai
#' mindmap-basic: Mind Map with Colored Branches
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 89/100 | Created: 2026-12-23

library(ggplot2)
library(dplyr)
library(tidyr)
library(ragg)

# Theme tokens
THEME    <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG  <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK      <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint palette: one hue per main branch, in branch order
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants: canvas geometry in inches, so text widths and positions share one unit
PANEL_W    <- 7.7    # 8 in canvas minus the side margins
PANEL_H    <- 3.85   # 4.5 in canvas minus the title and the margins
ROOT_PT    <- 12     # central topic
BRANCH_PT  <- 10     # main branches
IDEA_PT    <- 8      # deeper ideas
LABEL_PAD  <- 0.05   # space between a label and the ends of its underline
LINK_GAP   <- 0.32   # horizontal run of each curve
BRANCH_GAP <- 0.7    # extra vertical slots between two main branches
SLOT_MAX   <- 0.27  # largest vertical step between neighbouring leaves

# Columns: set these to your table's column names
NODE          <- "Node"           # role: node
PARENT        <- "Parent"         # role: parent
LABEL         <- "Label"          # role: label
SIBLING_ORDER <- "Sibling order"  # role: sibling_order

# Data: replace this block with your own table, for example df <- read.csv("mindmap.csv", check.names = FALSE)
ideas_table <- matrix(ncol = 4, byrow = TRUE, c(
  "trip",      "",          "Trip to Portugal", NA,
  "transport", "trip",      "Transport",        "1",
  "flights",   "transport", "Flights",          "1",
  "outbound",  "flights",   "Outbound",         "1",
  "return",    "flights",   "Return",           "2",
  "rail_pass", "transport", "Rail pass",        "2",
  "transfer",  "transport", "Airport transfer", "3",
  "car",       "transport", "Car rental",       "4",
  "stay",      "trip",      "Stay",             "2",
  "lisbon",    "stay",      "Lisbon hotel",     "1",
  "porto",     "stay",      "Porto guesthouse", "2",
  "algarve",   "stay",      "Beach villa",      "3",
  "sights",    "trip",      "Sights",           "3",
  "belem",     "sights",    "Belém Tower",      "1",
  "sintra",    "sights",    "Sintra",           "2",
  "douro",     "sights",    "Douro Valley",     "3",
  "cruise",    "douro",     "River cruise",     "1",
  "vineyards", "douro",     "Vineyards",        "2",
  "old_town",  "sights",    "Old town walk",    "4",
  "food",      "trip",      "Food",             "4",
  "nata",      "food",      "Pastel de nata",   "1",
  "seafood",   "food",      "Seafood",          "2",
  "port_wine", "food",      "Port tasting",     "3",
  "budget",    "trip",      "Budget",           "5",
  "daily",     "budget",    "Daily spend",      "1",
  "insurance", "budget",    "Insurance",        "2",
  "tickets",   "budget",    "Entry tickets",    "3",
  "packing",   "trip",      "Packing",          "6",
  "documents", "packing",   "Documents",        "1",
  "passport",  "documents", "Passport",         "1",
  "bookings",  "documents", "Booking copies",   "2",
  "sun_gear",  "packing",   "Sun gear",         "2",
  "shoes",     "packing",   "Walking shoes",    "3",
  "adapter",   "packing",   "Plug adapter",     "4"
))
df <- tibble::tibble(
  !!NODE          := ideas_table[, 1],
  !!PARENT        := ideas_table[, 2],
  !!LABEL         := ideas_table[, 3],
  !!SIBLING_ORDER := as.integer(ideas_table[, 4])
)

# Plot: reads only df and the constants above
nodes <- tibble(
  id     = as.character(df[[NODE]]),
  parent = as.character(df[[PARENT]]),
  label  = coalesce(as.character(df[[LABEL]]), as.character(df[[NODE]]), ""),
  order  = suppressWarnings(as.numeric(df[[SIBLING_ORDER]])),
  row    = seq_len(nrow(df))
) |>
  filter(!is.na(id), !duplicated(id))
root_id <- with(nodes, id[c(which(is.na(parent) | parent == ""), 1)[1]])
nodes <- nodes |>
  mutate(parent = if_else(id == root_id, NA_character_,
                          if_else(parent %in% id & parent != id, parent, root_id))) |>
  group_by(parent) |>
  mutate(rank = rank(coalesce(order, Inf) * 1e6 + row, ties.method = "first")) |>
  ungroup()

# Depth, main branch and a sort key that follows sibling order, level by level
nodes <- nodes |>
  mutate(depth = if_else(id == root_id, 0L, NA_integer_), key = if_else(id == root_id, "", NA_character_),
         branch = NA_character_)
for (level in seq_len(nrow(nodes))) {
  known <- nodes |> filter(!is.na(depth)) |> select(parent = id, p_depth = depth, p_key = key, p_branch = branch)
  nodes <- nodes |>
    left_join(known, by = "parent") |>
    mutate(new = is.na(depth) & !is.na(p_depth),
           depth = if_else(new, p_depth + 1L, depth),
           key = if_else(new, paste0(p_key, sprintf("%05d", rank)), key),
           branch = if_else(new, if_else(depth == 1L, id, p_branch), branch)) |>
    select(-p_depth, -p_key, -p_branch)
  if (!any(with(nodes, new))) break
}
nodes <- nodes |> filter(!is.na(depth)) |> select(-new)

# Branches in sibling order; split them into a right and a left half with leaf counts as even as possible
nodes <- nodes |> mutate(is_leaf = depth > 0 & !(id %in% parent))
leaf_counts <- nodes |> filter(is_leaf) |> count(branch, name = "leaves")
branches <- nodes |>
  filter(depth == 1L) |>
  arrange(key) |>
  left_join(leaf_counts, by = c("id" = "branch")) |>
  mutate(branch_rank = row_number(), leaves = pmax(1, coalesce(leaves, 0L)))
cut_at <- with(branches, which.min(abs(cumsum(leaves) - sum(leaves) / 2)))
branches <- branches |> mutate(side = if_else(branch_rank <= cut_at, 1, -1))
nodes <- nodes |>
  left_join(branches |> select(branch = id, branch_rank, side), by = "branch") |>
  mutate(side = coalesce(side, 0), size_pt = case_when(depth == 0 ~ ROOT_PT, depth == 1 ~ BRANCH_PT, TRUE ~ IDEA_PT))

# Vertical slots: right side runs clockwise from the top, left side from the bottom up
leaves <- nodes |>
  filter(is_leaf | (depth == 1L & !(id %in% parent))) |>
  arrange(side, if_else(side > 0, branch_rank, -branch_rank), key) |>
  group_by(side) |>
  mutate(slot = row_number() - 1 + BRANCH_GAP * (cumsum(branch_rank != lag(branch_rank, default = first(branch_rank))))) |>
  ungroup()
slot_span <- with(leaves, max(1, tapply(slot, side, max)))
slot_step <- min(SLOT_MAX, (PANEL_H - 0.25) / slot_span)
leaves <- leaves |> group_by(side) |> mutate(y = -(slot - max(slot) / 2) * slot_step) |> ungroup()
nodes <- nodes |> left_join(leaves |> select(id, y), by = "id")
max_depth <- with(nodes, max(depth))
for (d in rev(seq_len(max_depth))) {
  child_y <- nodes |> filter(depth == d) |> group_by(parent) |>
    summarise(cy = (min(y, na.rm = TRUE) + max(y, na.rm = TRUE)) / 2, .groups = "drop")
  nodes <- nodes |> left_join(child_y, by = c("id" = "parent")) |>
    mutate(y = coalesce(y, cy)) |> select(-cy)
}
nodes <- nodes |> mutate(y = if_else(depth == 0L, 0, y))

# Horizontal layout: each idea sits on an underline as wide as its label, children start at its far end
nodes <- nodes |>
  mutate(width = systemfonts::string_width(label, size = size_pt, res = 72,
                                         weight = if_else(depth <= 1L, "bold", "normal")) / 72 + 2 * LABEL_PAD)
root_half <- with(nodes, width[depth == 0L] / 2 + 0.08)
nodes <- nodes |> mutate(x0 = if_else(depth == 0L, 0, NA_real_), x1 = x0)
for (d in seq_len(max_depth)) {
  ends <- nodes |> filter(depth == d - 1L) |> select(parent = id, px1 = x1)
  nodes <- nodes |> left_join(ends, by = "parent") |>
    mutate(x0 = if_else(depth == d, px1 + side * (d == 1L) * root_half, x0),
           x1 = if_else(depth == d, x0 + side * width, x1)) |>
    select(-px1)
}
# Each level adds one curve run; shorten the runs so the widest path still fits the panel
fit_gap <- with(filter(nodes, depth > 0), min((PANEL_W / 2 - 0.05 - abs(x1)) / depth))
link_gap <- max(0.12, min(LINK_GAP, fit_gap))
nodes <- nodes |> mutate(x0 = x0 + side * depth * link_gap, x1 = x1 + side * depth * link_gap)

# Edges: smooth S-curves from the parent's far end to the child's underline, thinner per level
ideas <- nodes |>
  filter(depth > 0) |>
  left_join(nodes |> select(parent = id, px = x1, py = y), by = "parent") |>
  mutate(px = if_else(depth == 1L, 0, px),
         linewidth = 2.6 * 0.55^(depth - 1),
         branch_label = factor(branch, levels = with(branches, id)))
curves <- ideas |>
  crossing(t = seq(0, 1, length.out = 60)) |>
  mutate(cx = px + (x0 - px) * t, cy = py + (y - py) * (3 * t^2 - 2 * t^3))

p <- ggplot() +
  geom_path(data = curves, aes(x = cx, y = cy, group = id, colour = branch_label, linewidth = linewidth),
            lineend = "round") +
  geom_segment(data = ideas, aes(x = x0, xend = x1, y = y, yend = y, colour = branch_label, linewidth = linewidth),
               lineend = "round") +
  geom_text(data = ideas,
            aes(x = x0 + side * LABEL_PAD, y = y + 0.02 + linewidth * 0.75 / 25.4 / 2, label = label,
                hjust = if_else(side > 0, 0, 1), size = size_pt,
                fontface = if_else(depth == 1L, "bold", "plain")),
            vjust = 0, colour = INK, size.unit = "pt") +
  geom_label(data = nodes |> filter(depth == 0L), aes(x = 0, y = 0, label = label),
             size = ROOT_PT, size.unit = "pt", fontface = "bold", fill = INK, colour = PAGE_BG,
             label.padding = unit(0.08, "in"), label.r = unit(0.12, "in"), linewidth = 0) +
  scale_colour_manual(values = rep_len(IMPRINT_PALETTE, nrow(branches)), guide = "none") +
  scale_linewidth_identity() +
  scale_size_identity() +
  coord_cartesian(xlim = c(-PANEL_W / 2, PANEL_W / 2), ylim = c(-PANEL_H / 2, PANEL_H / 2), expand = FALSE, clip = "off") +
  labs(title = "mindmap-basic · r · ggplot2 · anyplot.ai") +
  theme_void(base_size = 8) +
  theme(
    plot.background = element_rect(fill = PAGE_BG, colour = PAGE_BG),
    plot.title      = element_text(colour = INK, size = 12, face = "bold", hjust = 0.5,
                                   margin = margin(t = 4, b = 6)),
    plot.margin     = margin(t = 0.1, r = 0.15, b = 0.15, l = 0.15, unit = "in")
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
