#' anyplot.ai
#' point-basic: Point Estimate Plot
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-09-05

library(ggplot2)
library(dplyr)
library(ragg)

# --- Theme tokens -------------------------------------------------------
THEME    <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG  <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK      <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID     <- alpha(INK, 0.15) # INK at 15 %, the style guide's grid tone
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314") # Imprint palette

# Columns: set these to your table's column names
SITE     <- "Site"                               # role: category
ESTIMATE <- "Standardized Effect Size (95% CI)"  # role: estimate
LOWER    <- "Lower bound"                        # role: lower_bound
UPPER    <- "Upper bound"                        # role: upper_bound

# Data: replace this block with your own table, for example df <- read.csv("trial.csv", check.names = FALSE)
# Simulated standardized mean difference (effect size) from a multi-site
# clinical trial. Each site draws its own sample, so the 95% CI width varies
# naturally with sample size rather than being hand-picked.
set.seed(42)
sites <- sprintf("Site %02d", 1:10)
n_per_site <- c(40, 65, 120, 30, 200, 55, 90, 150, 45, 75)
true_effect <- 0.35

trial_results <- lapply(seq_along(sites), function(i) {
  n <- n_per_site[i]
  sample_effect <- rnorm(n, mean = true_effect, sd = 1)
  se <- sd(sample_effect) / sqrt(n)
  estimate <- mean(sample_effect)
  tibble::tibble(
    !!SITE     := sites[i],
    !!ESTIMATE := estimate,
    !!LOWER    := estimate - qt(0.975, df = n - 1) * se,
    !!UPPER    := estimate + qt(0.975, df = n - 1) * se
  )
})

df <- bind_rows(trial_results)

# Plot: reads only df and the constants above
# Sorted by estimate, largest at the top
df <- df |>
  arrange(.data[[ESTIMATE]]) |>
  mutate(across(all_of(SITE), \(v) factor(v, levels = unique(v))))

p <- ggplot(df, aes(x = .data[[ESTIMATE]], y = .data[[SITE]])) +
  geom_vline(xintercept = 0, linetype = "dashed", linewidth = 0.5, color = INK_SOFT) +
  geom_errorbar(
    aes(xmin = .data[[LOWER]], xmax = .data[[UPPER]]),
    orientation = "y", width = 0.25, linewidth = 0.8, color = IMPRINT_PALETTE[1]
  ) +
  geom_point(size = 3.5, color = IMPRINT_PALETTE[1]) +
  labs(
    x = ESTIMATE,
    y = NULL,
    title = "point-basic · r · ggplot2 · anyplot.ai"
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.y = element_blank(),
    panel.grid.minor  = element_blank(),
    panel.grid.major.x = element_line(color = GRID, linewidth = 0.2),
    axis.title        = element_text(color = INK, size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    axis.ticks        = element_blank(),
    plot.title        = element_text(color = INK, size = 12),
    plot.margin       = margin(12, 16, 12, 12)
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
