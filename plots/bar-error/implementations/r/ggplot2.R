#' anyplot.ai
#' bar-error: Bar Chart with Error Bars
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-11-30

library(ggplot2)
library(dplyr)
library(ragg)

# --- Theme tokens -------------------------------------------------------
THEME    <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG  <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK      <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID     <- alpha(INK, 0.15)

# Imprint palette: the single series takes position 1
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
TREATMENT  <- "Fertilizer Treatment"      # role: category
YIELD      <- "Crop Yield (tons/hectare)" # role: value
YIELD_SD   <- "Yield SD (tons/hectare)"   # role: error
REPLICATES <- "Replicate plots"           # role: extra

# Data: replace this block with your own table, for example df <- read.csv("trial.csv", check.names = FALSE)
# Simulated field trial: crop yield across fertilizer treatments, 8 replicate plots each.
set.seed(42)
treatments <- c("Control", "Nitrogen", "Phosphorus", "Potassium", "NPK Mix", "Compost")
true_means <- c(3.2, 5.8, 4.6, 4.9, 7.4, 6.1)
true_sds <- c(0.5, 0.7, 0.6, 0.55, 0.65, 0.6)
n_reps <- 8

replicate_yields <- bind_rows(lapply(seq_along(treatments), function(i) {
  tibble::tibble(
    treatment = treatments[i],
    yield = rnorm(n_reps, mean = true_means[i], sd = true_sds[i])
  )
}))

df <- replicate_yields %>%
  group_by(treatment) %>%
  summarise(mean_yield = mean(yield), sd_yield = sd(yield), n = n()) %>%
  transmute(
    !!TREATMENT  := treatment,
    !!YIELD      := mean_yield,
    !!YIELD_SD   := sd_yield,
    !!REPLICATES := n
  )

# Plot: reads only df and the constants above
# Rank by mean; reversed levels so coord_flip() puts the top-ranked treatment on top.
df <- df %>%
  arrange(desc(.data[[YIELD]])) %>%
  mutate(!!TREATMENT := factor(.data[[TREATMENT]], levels = rev(.data[[TREATMENT]])))

plot_title <- "Crop Yield by Fertilizer Treatment · bar-error · r · ggplot2 · anyplot.ai"
title_fontsize <- round(12 * 67 / nchar(plot_title))
n_plots <- max(df[[REPLICATES]], na.rm = TRUE)

p <- ggplot(df, aes(x = .data[[TREATMENT]], y = .data[[YIELD]])) +
  geom_col(fill = IMPRINT_PALETTE[1], width = 0.6) +
  geom_errorbar(
    aes(ymin = .data[[YIELD]] - .data[[YIELD_SD]], ymax = .data[[YIELD]] + .data[[YIELD_SD]]),
    width = 0.2, color = INK, linewidth = 0.6
  ) +
  geom_text(
    aes(y = .data[[YIELD]] + .data[[YIELD_SD]], label = sprintf("%.1f", .data[[YIELD]])),
    hjust = -0.4, size = 3, color = INK
  ) +
  coord_flip(clip = "off") +
  scale_y_continuous(
    labels = scales::label_number(suffix = " t/ha"),
    expand = expansion(mult = c(0, 0.1))
  ) +
  labs(
    title = plot_title,
    subtitle = sprintf("Ranked by mean yield (highest first) · error bars show ±1 SD across %s replicate plots per treatment", format(n_plots)),
    x = TREATMENT,
    y = YIELD
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.y = element_blank(),
    panel.grid.minor  = element_blank(),
    panel.grid.major.x = element_line(color = GRID, linewidth = 0.3),
    axis.title        = element_text(color = INK, size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    axis.ticks        = element_blank(),
    plot.title        = element_text(color = INK, size = title_fontsize, face = "bold"),
    plot.subtitle     = element_text(color = INK_SOFT, size = 9)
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
