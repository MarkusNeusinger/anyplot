#' anyplot.ai
#' bar-stacked: Stacked Bar Chart
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(ragg)
library(scales)

# --- Theme tokens -------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)

# Imprint categorical palette — first series is always brand green
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# --- Columns ------------------------------------------------------------
MONTH      <- "Month"          # role: category
DEPARTMENT <- "Department"     # role: component
EXPENSE    <- "Expense ($K)"   # role: value

# Data
# Monthly department budget breakdown, in thousands of dollars.
set.seed(42)
department_baseline <- c(Engineering = 120, Sales = 80, Marketing = 50, Support = 40)

df <- tibble::tibble(
  !!MONTH      := rep(month.abb[1:6], times = length(department_baseline)),
  !!DEPARTMENT := rep(names(department_baseline), each = 6),
  !!EXPENSE    := as.vector(sapply(department_baseline, function(base) {
    pmax(round(base + rnorm(6, mean = 0, sd = base * 0.12)), 5)
  }))
)

# Plot
df <- df |> mutate(
  !!MONTH := factor(.data[[MONTH]], levels = unique(.data[[MONTH]])),
  # ggplot2 stacks the first level on top: reversed levels put the largest component at the base
  !!DEPARTMENT := factor(.data[[DEPARTMENT]], levels = rev(unique(.data[[DEPARTMENT]])))
)

totals_df <- df |>
  group_by(.data[[MONTH]]) |>
  summarise(total = sum(.data[[EXPENSE]]), .groups = "drop")

# In-segment label color: dark ink on light fills, white on dark fills
fill_colors <- setNames(rep_len(IMPRINT_PALETTE, nlevels(df[[DEPARTMENT]])),
                        rev(levels(df[[DEPARTMENT]])))
fill_luma   <- colSums(col2rgb(fill_colors) * c(0.299, 0.587, 0.114)) / 255
label_colors <- ifelse(fill_luma > 0.5, "#1A1A17", "#FFFFFF")
label_colors <- setNames(label_colors, names(fill_colors))

p <- ggplot(df, aes(x = .data[[MONTH]], y = .data[[EXPENSE]], fill = .data[[DEPARTMENT]])) +
  geom_col(position = "stack", width = 0.65, color = PAGE_BG, linewidth = 0.3) +
  geom_text(
    aes(label = dollar(.data[[EXPENSE]], prefix = "$", suffix = "K"),
        color = .data[[DEPARTMENT]]),
    position = position_stack(vjust = 0.5),
    size = 2.6,
    fontface = "bold",
    show.legend = FALSE
  ) +
  geom_text(
    data = totals_df,
    aes(x = .data[[MONTH]], y = total, label = dollar(total, prefix = "$", suffix = "K")),
    inherit.aes = FALSE,
    vjust = -0.6,
    size = 3.2,
    color = INK
  ) +
  scale_fill_manual(values = fill_colors) +
  scale_color_manual(values = label_colors) +
  scale_y_continuous(
    labels = label_dollar(prefix = "$", suffix = "K"),
    expand = expansion(mult = c(0, 0.12))
  ) +
  labs(
    title = "bar-stacked · r · ggplot2 · anyplot.ai",
    x = MONTH,
    y = EXPENSE,
    fill = DEPARTMENT
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.x = element_blank(),
    panel.grid.minor   = element_blank(),
    panel.grid.major.y = element_line(color = GRID, linewidth = 0.3),
    axis.ticks         = element_blank(),
    axis.title         = element_text(color = INK, size = 10),
    axis.text          = element_text(color = INK_SOFT, size = 8),
    plot.title         = element_text(color = INK, size = 12),
    legend.background  = element_rect(fill = ELEVATED_BG, color = NA),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.title       = element_text(color = INK, size = 10),
    legend.position    = "right"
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
