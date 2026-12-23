#' anyplot.ai
#' heatmap-missingness: Missing Data Matrix (Nullity Matrix)
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 87/100 | Created: 2026-12-23

library(ggplot2)
library(dplyr)
library(tidyr)
library(scales)
library(ragg)
library(patchwork)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)
BRAND       <- "#009E73"  # Imprint palette position 1: the present cells
MISSING_BG  <- PAGE_BG    # a missing cell stays empty and shows the page

# Constants
STATE_LEVELS <- c("Present", "Missing")
is_present <- function(v) if (is.character(v)) !is.na(v) & trimws(v) != "" else !is.na(v)

# Columns: set these to your table's column names
RECORD    <- "Record"  # role: record
VARIABLES <- c(        # role: variable_
  "Survey date", "Station", "Species", "Individuals counted", "Air temp (°C)",
  "Water temp (°C)", "Water depth (cm)", "Dissolved O2 (mg/L)", "Wind (km/h)", "Cloud cover (%)"
)

# Data: replace this block with your own table, for example df <- read.csv("survey.csv", check.names = FALSE)
set.seed(42)
n_records <- 200
scatter_gaps <- function(v, share) replace(v, sample(length(v), round(share * length(v))), NA)
sonde_failure <- 118:141  # the water sonde logged nothing for these records
df <- tibble::tibble(
  !!RECORD       := seq_len(n_records),
  !!VARIABLES[1] := as.Date("2026-04-01") + (seq_len(n_records) - 1) %/% 2,
  !!VARIABLES[2] := scatter_gaps(sample(c("Reed bed N", "Reed bed S", "Open water", "Mudflat"), n_records, TRUE), 0.02),
  !!VARIABLES[3] := scatter_gaps(sample(c("Grey heron", "Little egret", "Common teal", "Eurasian coot", "Mute swan"), n_records, TRUE), 0.06),
  !!VARIABLES[4] := scatter_gaps(rpois(n_records, 6), 0.04),
  !!VARIABLES[5] := scatter_gaps(round(rnorm(n_records, 14, 4), 1), 0.03),
  !!VARIABLES[6] := replace(scatter_gaps(round(rnorm(n_records, 12, 2.5), 1), 0.03), sonde_failure, NA),
  !!VARIABLES[7] := replace(scatter_gaps(round(rnorm(n_records, 46, 9)), 0.02), sonde_failure, NA),
  !!VARIABLES[8] := replace(scatter_gaps(round(rnorm(n_records, 8.4, 1.1), 2), 0.05), sonde_failure, NA),
  !!VARIABLES[9] := scatter_gaps(round(rgamma(n_records, 3, 0.25)), 0.08),
  !!VARIABLES[10] := scatter_gaps(sample(seq(0, 100, 10), n_records, TRUE), 0.12)
)

# Plot: reads only df and the constants above
presence <- df |>
  mutate(across(all_of(VARIABLES), is_present)) |>
  pivot_longer(all_of(VARIABLES), names_to = "variable", values_to = "present") |>
  mutate(
    variable = factor(variable, levels = VARIABLES),
    state    = factor(if_else(present, STATE_LEVELS[1], STATE_LEVELS[2]), levels = STATE_LEVELS)
  )

shares <- presence |>
  group_by(variable) |>
  summarise(share = mean(present), .groups = "drop") |>
  mutate(label = percent(share, accuracy = 0.1))

per_record <- presence |>
  group_by(.data[[RECORD]]) |>
  summarise(n_present = sum(present), .groups = "drop") |>
  arrange(.data[[RECORD]])

record_range <- range(df[[RECORD]], na.rm = TRUE)
label_y      <- record_range[2] + 0.04 * diff(record_range) + 1

base_theme <- theme_minimal(base_size = 8) +
  theme(
    plot.background  = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background = element_rect(fill = PAGE_BG, color = NA),
    panel.grid       = element_blank(),
    axis.title       = element_text(color = INK, size = 10),
    axis.text        = element_text(color = INK_SOFT, size = 8),
    axis.ticks       = element_blank()
  )

matrix_plot <- ggplot(presence, aes(x = variable, y = .data[[RECORD]], fill = state)) +
  geom_tile(width = 0.86, height = 1) +
  geom_text(
    data = shares, aes(x = variable, y = label_y, label = label),
    inherit.aes = FALSE, color = INK, size = 3.1, fontface = "bold", vjust = 0.5
  ) +
  scale_x_discrete(position = "top", labels = label_wrap(10)) +
  scale_y_reverse(breaks = breaks_pretty(n = 8), expand = expansion(mult = c(0.01, 0.01))) +
  scale_fill_manual(values = c(Present = BRAND, Missing = MISSING_BG), drop = FALSE, name = NULL) +
  guides(fill = guide_legend(override.aes = list(colour = INK_SOFT, linewidth = 0.4))) +
  coord_cartesian(clip = "off") +
  labs(x = NULL, y = paste(RECORD, "(table order)")) +
  base_theme +
  theme(
    axis.text.x       = element_text(color = INK, size = 8, vjust = 0, lineheight = 0.95),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    legend.position   = "bottom",
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.key.size   = unit(0.32, "cm"),
    legend.background = element_rect(fill = PAGE_BG, color = NA),
    legend.margin     = margin(2, 0, 0, 0),
    plot.margin       = margin(4, 6, 2, 4)
  )

spark_plot <- ggplot(per_record, aes(x = n_present, y = .data[[RECORD]])) +
  geom_path(color = BRAND, linewidth = 0.55) +
  expand_limits(y = c(record_range[1] - 0.5, label_y)) +  # same row range as the matrix, so records align
  scale_y_reverse(expand = expansion(mult = c(0.01, 0.01))) +
  scale_x_continuous(
    limits = c(0, length(VARIABLES)), breaks = c(0, length(VARIABLES)),
    position = "top", expand = expansion(mult = c(0.02, 0.08))
  ) +
  labs(x = "Variables\npresent", y = NULL) +
  base_theme +
  theme(
    axis.text.y      = element_blank(),
    axis.title.x     = element_text(color = INK, size = 8, lineheight = 0.95),
    panel.grid.major.x = element_line(color = GRID, linewidth = 0.3),
    plot.margin      = margin(4, 4, 2, 2)
  )

p <- matrix_plot + spark_plot +
  plot_layout(widths = c(10, 1.1)) +
  plot_annotation(
    title = "heatmap-missingness · r · ggplot2 · anyplot.ai",
    theme = theme(
      plot.background = element_rect(fill = PAGE_BG, color = PAGE_BG),
      plot.title      = element_text(color = INK, size = 12, face = "bold", margin = margin(2, 0, 6, 0))
    )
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
