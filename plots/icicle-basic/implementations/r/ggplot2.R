#' anyplot.ai
#' icicle-basic: Basic Icicle Chart
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens
THEME    <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG  <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK      <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
# Imprint palette: all eight positions, one per top-level branch in order
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
NAME   <- "Name"          # role: name
PARENT <- "Parent"        # role: parent
VALUE  <- "Size (KB)"     # role: value

# Data: replace this block with your own table, for example df <- read.csv("tree.csv", check.names = FALSE)
# File system hierarchy: folders have no value, files carry their size in KB
set.seed(42)
df <- tibble::tribble(
  ~name,                 ~parent,        ~value,
  "project",             NA,             NA,
  "src",                 "project",      NA,
  "docs",                "project",      NA,
  "tests",               "project",      NA,
  "assets",              "project",      NA,
  "config",              "project",      NA,
  "components",          "src",          NA,
  "utils",               "src",          NA,
  "hooks",               "src",          NA,
  "api",                 "src",          NA,
  "guides",              "docs",         NA,
  "api-docs",            "docs",         NA,
  "unit",                "tests",        NA,
  "integration",         "tests",        NA,
  "images",              "assets",       NA,
  "fonts",               "assets",       NA,
  "Button.tsx",          "components",   18,
  "Modal.tsx",           "components",   24,
  "Table.tsx",           "components",   31,
  "format.ts",           "utils",         9,
  "validate.ts",         "utils",        12,
  "useAuth.ts",          "hooks",         7,
  "useFetch.ts",         "hooks",         6,
  "client.ts",           "api",          15,
  "routes.ts",           "api",          11,
  "getting-started.md",  "guides",        8,
  "deployment.md",       "guides",       14,
  "endpoints.md",        "api-docs",     19,
  "Button.test.ts",      "unit",         10,
  "Table.test.ts",       "unit",         13,
  "auth.test.ts",        "integration",  22,
  "logo.svg",            "images",        5,
  "hero.png",            "images",       48,
  "Inter.woff2",         "fonts",        36,
  "ci.yml",              "config",        4,
  "build.config.js",     "config",        6,
  "eslint.config.js",    "config",       20,
  "tsconfig.json",       "config",       15
)
df <- df |> rename(!!NAME := name, !!PARENT := parent, !!VALUE := value)

# Plot: reads only df and the constants above
nodes <- tibble::tibble(id = df[[NAME]], size = df[[VALUE]])
n <- nrow(nodes)
parent_row <- match(df[[PARENT]], df[[NAME]])

# Depth of each node from the root (one generation resolved per pass)
nodes$depth <- ifelse(is.na(parent_row), 0L, NA_integer_)
while (anyNA(nodes$depth)) {
  nodes$depth <- ifelse(is.na(nodes$depth), nodes$depth[parent_row] + 1L, nodes$depth)
}
max_depth <- max(nodes$depth)

# Node size = own value for leaves, sum of children for folders (bottom-up)
for (d in rev(seq_len(max_depth) - 1L)) {
  for (i in which(nodes$depth == d)) {
    kids <- which(parent_row == i)
    if (length(kids) > 0) nodes$size[i] <- sum(nodes$size[kids], na.rm = TRUE)
  }
}

# Horizontal extent: children split the span of their parent in proportion to size
nodes$x0 <- ifelse(nodes$depth == 0, 0, NA_real_)
nodes$x1 <- ifelse(nodes$depth == 0, nodes$size, NA_real_)
for (d in seq_len(max_depth) - 1L) {
  for (i in which(nodes$depth == d)) {
    kids <- which(parent_row == i)
    if (length(kids) == 0) next
    cum_end <- cumsum(nodes$size[kids]) / sum(nodes$size[kids]) * (nodes$x1[i] - nodes$x0[i])
    nodes$x0[kids] <- nodes$x0[i] + c(0, head(cum_end, -1))
    nodes$x1[kids] <- nodes$x0[i] + cum_end
  }
}

# Vertical position: root row at top, deeper levels stack below it
nodes$y1 <- max_depth + 1 - nodes$depth
nodes$y0 <- nodes$y1 - 1

# Branch = position of the top-level folder each node descends from (0 = root)
nodes$branch <- ifelse(nodes$depth == 1, seq_len(n), NA_integer_)
nodes$branch <- ifelse(nodes$depth == 0, 0L, nodes$branch)
for (d in seq_len(max_depth)[-1]) {
  nodes$branch <- ifelse(nodes$depth == d, nodes$branch[parent_row], nodes$branch)
}
branch_rank <- match(nodes$branch, sort(unique(nodes$branch[nodes$depth == 1])))

px_per_unit <- 3200 / max(nodes$size[nodes$depth == 0])

nodes <- nodes |>
  mutate(
    fill_color  = ifelse(depth == 0, INK, IMPRINT_PALETTE[branch_rank]),
    depth_alpha = pmax(0.35, 1 - 0.225 * pmax(depth - 1, 0)),
    # Level-1 fills are identical in both themes, so each label takes the fixed
    # dark or light ink that contrasts more with its own fill.
    fill_lum    = colSums(c(0.2126, 0.7152, 0.0722) *
                            (col2rgb(fill_color) / 255)^2.2),
    label_color = case_when(
      depth == 0 ~ PAGE_BG,
      depth == 1 & (1.05 / (fill_lum + 0.05)) >= ((fill_lum + 0.05) / 0.06) ~ "#FAF8F1",
      depth == 1 ~ "#1A1A17",
      TRUE ~ INK
    ),
    width       = x1 - x0,
    # A label only fits if the rect is wider than its own text at render size,
    # so text never spills past a narrow cell.
    char_px        = if_else(depth <= 1, 30, 24.3),
    required_width = (nchar(id) * char_px * 1.15) / px_per_unit,
    show_label     = width >= required_width
  )

headers <- filter(nodes, show_label, depth <= 1)
leaves  <- filter(nodes, show_label, depth > 1)

p <- ggplot(nodes) +
  geom_rect(
    aes(xmin = x0, xmax = x1, ymin = y0, ymax = y1,
        fill = fill_color, alpha = depth_alpha),
    color = PAGE_BG, linewidth = 0.4
  ) +
  geom_text(
    data = headers,
    aes(x = (x0 + x1) / 2, y = (y0 + y1) / 2, label = id, color = label_color),
    size = 3.2, fontface = "bold"
  ) +
  geom_text(
    data = leaves,
    aes(x = (x0 + x1) / 2, y = (y0 + y1) / 2, label = id, color = label_color),
    size = 2.8
  ) +
  scale_fill_identity() +
  scale_alpha_identity() +
  scale_color_identity() +
  scale_x_continuous(expand = c(0, 0)) +
  scale_y_continuous(expand = c(0, 0)) +
  labs(title = "icicle-basic · r · ggplot2 · anyplot.ai") +
  theme_void(base_size = 8) +
  theme(
    plot.background  = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background = element_rect(fill = PAGE_BG, color = NA),
    plot.title = element_text(color = INK, size = 12, hjust = 0, margin = margin(b = 10)),
    plot.margin = margin(t = 14, r = 18, b = 10, l = 18)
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
