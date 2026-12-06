#' anyplot.ai
#' bar-tornado-sensitivity: Tornado Diagram for Sensitivity Analysis
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"

# Imprint palette — Low Input (position 1) and High Input (position 2)
COLOR_LOW  <- "#009E73"  # brand green — first series
COLOR_HIGH <- "#C475FD"  # lavender — second series

# Columns: set these to your table's column names
PARAMETER  <- "Parameter"                          # role: parameter
LOW_VALUE  <- "NPV at low input (USD Millions)"    # role: low_value
HIGH_VALUE <- "NPV at high input (USD Millions)"   # role: high_value
BASE_VALUE <- "Net Present Value (USD Millions)"   # role: base_value

# Data: replace this block with your own table, for example df <- read.csv("sensitivity.csv", check.names = FALSE)
# Solar energy project: NPV when each parameter is at its low/high bound, base case $42.5M
set.seed(42)
df <- tibble::tibble(
  !!PARAMETER  := c(
    "Electricity Price", "Discount Rate", "Construction Cost", "Capacity Factor",
    "Operating Cost", "Project Lifetime", "Financing Rate", "Tax Rate", "Land Lease Cost"
  ),
  !!LOW_VALUE  := c(28.0, 58.5, 51.8, 34.8, 46.2, 37.5, 48.3, 46.0, 43.5),
  !!HIGH_VALUE := c(57.0, 26.5, 33.2, 51.5, 38.8, 47.5, 37.2, 39.0, 41.8),
  !!BASE_VALUE := 42.5
)

# Plot: reads only df and the constants above
base_npv <- df[[BASE_VALUE]][1]
label_gap <- 0.0125 * diff(range(c(df[[LOW_VALUE]], df[[HIGH_VALUE]])))

# Sort by range ascending: smallest range at bottom, widest at top (tornado shape)
df <- df |>
  mutate(range = abs(.data[[HIGH_VALUE]] - .data[[LOW_VALUE]])) |>
  arrange(range) |>
  mutate(
    param_f = factor(.data[[PARAMETER]], levels = .data[[PARAMETER]]),
    y_pos   = as.integer(param_f)
  )

# Bold the top parameter (widest range = most sensitive) to guide viewer's eye
y_faces <- c(rep("plain", nrow(df) - 1L), "bold")

# Build bar segments: one row per (parameter x scenario) with tip label coords
bar_h <- 0.35

df_bars <- bind_rows(
  df |> transmute(
    y_pos,
    xmin        = pmin(.data[[LOW_VALUE]], base_npv),
    xmax        = pmax(.data[[LOW_VALUE]], base_npv),
    outer_x     = .data[[LOW_VALUE]],
    label_hjust = if_else(.data[[LOW_VALUE]] > base_npv, 0, 1),
    scenario    = "Low Input"
  ),
  df |> transmute(
    y_pos,
    xmin        = pmin(.data[[HIGH_VALUE]], base_npv),
    xmax        = pmax(.data[[HIGH_VALUE]], base_npv),
    outer_x     = .data[[HIGH_VALUE]],
    label_hjust = if_else(.data[[HIGH_VALUE]] > base_npv, 0, 1),
    scenario    = "High Input"
  )
) |>
  mutate(
    ymin     = y_pos - bar_h,
    ymax     = y_pos + bar_h,
    scenario = factor(scenario, levels = c("Low Input", "High Input")),
    label    = sprintf("$%.1fM", outer_x),
    label_x  = if_else(label_hjust == 0L, outer_x + label_gap, outer_x - label_gap)
  )

title_text <- "bar-tornado-sensitivity · r · ggplot2 · anyplot.ai"

p <- ggplot(df_bars) +
  geom_rect(
    aes(xmin = xmin, xmax = xmax, ymin = ymin, ymax = ymax, fill = scenario),
    color = NA,
    alpha = 0.88
  ) +
  geom_text(
    aes(x = label_x, y = y_pos, label = label, hjust = label_hjust),
    color = INK_SOFT,
    size  = 2.6
  ) +
  geom_vline(
    xintercept = base_npv,
    color      = INK,
    linewidth  = 0.9
  ) +
  annotate(
    "text",
    x     = base_npv + 0.4,
    y     = Inf,
    label = sprintf("Base: $%.1fM", base_npv),
    color = INK_MUTED,
    size  = 3,
    hjust = 0,
    vjust = 1.4
  ) +
  scale_fill_manual(
    values = c("Low Input" = COLOR_LOW, "High Input" = COLOR_HIGH),
    name   = "Input Scenario"
  ) +
  scale_x_continuous(
    labels = function(x) sprintf("$%gM", x),
    expand = expansion(mult = 0.12)
  ) +
  scale_y_continuous(
    breaks = df$y_pos,
    labels = levels(df$param_f),
    expand = expansion(add = c(0.5, 0.8))
  ) +
  labs(
    title = title_text,
    x     = BASE_VALUE,
    y     = NULL
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG,     color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG,     color = NA),
    panel.grid.major.x = element_line(color = alpha(INK, 0.15), linewidth = 0.3),
    panel.grid.major.y = element_blank(),
    panel.grid.minor   = element_blank(),
    panel.border       = element_blank(),
    axis.line          = element_blank(),
    axis.title.x       = element_text(color = INK,        size = 10),
    axis.text.x        = element_text(color = INK_SOFT,   size = 8),
    axis.text.y        = element_text(color = INK,        size = 9,  hjust = 1,
                                      face = y_faces),
    axis.ticks.y       = element_blank(),
    plot.title         = element_text(color = INK,        size = 12, hjust = 0.5),
    legend.background  = element_rect(fill = ELEVATED_BG, color = NA),
    legend.text        = element_text(color = INK_SOFT,   size = 8),
    legend.title       = element_text(color = INK,        size = 9),
    legend.key.size    = unit(0.4, "cm"),
    legend.position    = "bottom",
    legend.direction   = "horizontal",
    legend.key         = element_rect(fill = ELEVATED_BG, color = NA),
    plot.margin        = margin(t = 15, r = 25, b = 10, l = 10)
  )

ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)
