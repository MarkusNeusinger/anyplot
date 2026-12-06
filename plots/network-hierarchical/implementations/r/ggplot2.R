#' anyplot.ai
#' network-hierarchical: Hierarchical Network Graph with Tree Layout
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
# Imprint palette
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
NODE   <- "node"    # role: node
PARENT <- "parent"  # role: parent
LABEL  <- "label"   # role: label
LEVEL  <- "level"   # role: level

# Data: replace this block with your own table, for example df <- read.csv("org.csv", check.names = FALSE)
set.seed(42)
df <- tibble::tibble(
  !!NODE := c("ceo", "vp_eng", "vp_sales", "vp_fin",
              "be_lead", "fe_lead", "eng_mgr",
              "sales1", "sales2",
              "fin_mgr",
              "dev1", "dev2", "dev3",
              "eng1", "eng2",
              "rep1", "rep2", "rep3"),
  !!PARENT := c(NA, "ceo", "ceo", "ceo",
                "vp_eng", "vp_eng", "vp_eng",
                "vp_sales", "vp_sales",
                "vp_fin",
                "be_lead", "be_lead", "fe_lead",
                "eng_mgr", "eng_mgr",
                "sales1", "sales1", "sales2"),
  !!LABEL := c("CEO", "VP\nEngineering", "VP\nSales", "VP\nFinance",
               "Backend\nLead", "Frontend\nLead", "Eng\nManager",
               "Sales\nManager", "Sales\nManager",
               "Finance\nManager",
               "Developer", "Developer", "Developer",
               "Engineer", "Engineer",
               "Sales\nRep", "Sales\nRep", "Sales\nRep"),
  !!LEVEL := c(0, 1, 1, 1,
               2, 2, 2,
               2, 2,
               2,
               3, 3, 3,
               3, 3,
               3, 3, 3)
)

# Plot: reads only df and the constants above
# Layered layout: each level on its own row, nodes centred and evenly spaced
nodes <- df |>
  group_by(.data[[LEVEL]]) |>
  mutate(x = row_number() - (n() + 1) / 2) |>
  ungroup() |>
  mutate(y = -.data[[LEVEL]] * 2.2)

edges <- nodes |>
  filter(!is.na(.data[[PARENT]])) |>
  select(all_of(PARENT), x_to = x, y_to = y) |>
  left_join(
    nodes |> select(!!PARENT := all_of(NODE), x_from = x, y_from = y),
    by = PARENT
  )

p <- ggplot() +
  geom_segment(
    data = edges,
    aes(x = x_from, y = y_from, xend = x_to, yend = y_to),
    color = INK_SOFT, linewidth = 0.5, alpha = 0.6
  ) +
  geom_point(
    data = nodes,
    aes(x = x, y = y),
    color = IMPRINT_PALETTE[1], size = 23
  ) +
  geom_text(
    data = nodes,
    aes(x = x, y = y, label = .data[[LABEL]]),
    size = 2.6, color = "#1A1A17", vjust = 0.5, hjust = 0.5,
    lineheight = 0.9, fontface = "plain"
  ) +
  labs(title = "network-hierarchical · r · ggplot2 · anyplot.ai", x = NULL, y = NULL) +
  theme_minimal(base_size = 14) +
  theme(
    plot.background = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background = element_rect(fill = PAGE_BG, color = NA),
    panel.grid = element_blank(),
    axis.text = element_blank(),
    axis.title = element_blank(),
    axis.ticks = element_blank(),
    plot.title = element_text(
      color = INK, size = 12, hjust = 0.5,
      margin = margin(b = 8, t = 6)
    ),
    plot.margin = margin(10, 20, 10, 20, "pt")
  ) +
  scale_x_continuous(expand = expansion(add = 0.8)) +
  scale_y_continuous(expand = expansion(add = 0.9))

# Save
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot = p,
  device = ragg::agg_png,
  width = 8,
  height = 4.5,
  units = "in",
  dpi = 400
)
