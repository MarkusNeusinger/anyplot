#' anyplot.ai
#' shap-summary: SHAP Summary Plot
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 86/100 | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(tibble)
library(scales)
library(ragg)

# --- Theme tokens ------------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint diverging ramp for marks: low feature value = blue, high = matte red
# (SHAP's own reading convention). The midpoint is the marks grey, which keeps
# 3:1 against the page and the legend card in both themes.
SHAP_LOW  <- "#4467A3"
SHAP_HIGH <- "#AE3030"
DIV_MID_MARKS <- if (THEME == "light") "#6B6A63" else "#686762"

# Columns: set these to your table's column names
FEATURE       <- "Feature"        # role: feature_names
SHAP_VALUE    <- "SHAP value"     # role: shap_values
FEATURE_VALUE <- "Feature value"  # role: feature_values

# Data: replace this block with your own table, for example df <- read.csv("shap.csv", check.names = FALSE)
# Simulated SHAP values from a gradient-boosted house-price model: one row per
# (sample, feature) pair with the feature's contribution to that sample's price
# and the feature's own value.
set.seed(42)
n_samples <- 220

make_feature <- function(name, raw, amplitude, noise_sd, shape = c("increasing", "decreasing", "hump")) {
  shape <- match.arg(shape)
  value_norm <- (raw - min(raw)) / (max(raw) - min(raw))
  trend <- switch(shape,
    increasing = (value_norm - 0.5) * 2,
    decreasing = (0.5 - value_norm) * 2,
    hump       = (1 - 4 * (value_norm - 0.5)^2 - 0.5) * 2
  )
  tibble::tibble(
    !!FEATURE       := name,
    !!SHAP_VALUE    := amplitude * trend + rnorm(n_samples, 0, noise_sd),
    !!FEATURE_VALUE := raw
  )
}

df <- bind_rows(
  make_feature("Living Area (sqft)", rnorm(n_samples, 1900, 650) |> pmax(420),
               amplitude = 42000, noise_sd = 7000, shape = "increasing"),
  make_feature("Distance to Downtown (km)", runif(n_samples, 1, 25),
               amplitude = 16000, noise_sd = 5000, shape = "hump"),
  make_feature("School Rating (1-10)", runif(n_samples, 1, 10),
               amplitude = 13000, noise_sd = 4500, shape = "increasing"),
  make_feature("House Age (years)", rnorm(n_samples, 25, 15) |> pmax(0),
               amplitude = 10000, noise_sd = 4000, shape = "decreasing"),
  make_feature("Bathrooms", rpois(n_samples, 2) + 1,
               amplitude = 7000, noise_sd = 3000, shape = "increasing"),
  make_feature("Crime Rate Index", runif(n_samples, 0, 100),
               amplitude = 5500, noise_sd = 2500, shape = "decreasing"),
  make_feature("Lot Size (sqft)", rnorm(n_samples, 8000, 3000) |> pmax(1500),
               amplitude = 4000, noise_sd = 2200, shape = "increasing"),
  make_feature("Has Garage", rbinom(n_samples, 1, 0.65),
               amplitude = 3000, noise_sd = 1800, shape = "increasing")
)

# Plot: reads only df and the constants above
# Rows ordered by mean |SHAP value| (most important at top); feature values are
# min-max normalised within each feature for the color scale.
importance <- df |>
  group_by(.data[[FEATURE]]) |>
  summarise(mean_abs_shap = mean(abs(.data[[SHAP_VALUE]])), .groups = "drop")
feature_order <- importance[[FEATURE]][order(importance$mean_abs_shap)]

df <- df |>
  group_by(.data[[FEATURE]]) |>
  mutate(value_norm = (.data[[FEATURE_VALUE]] - min(.data[[FEATURE_VALUE]])) /
           (max(.data[[FEATURE_VALUE]]) - min(.data[[FEATURE_VALUE]]))) |>
  ungroup() |>
  mutate(!!FEATURE := factor(.data[[FEATURE]], levels = feature_order))

# Star prefix on the top driver's axis label
axis_labels <- feature_order
axis_labels[length(axis_labels)] <- paste0("★ ", axis_labels[length(axis_labels)])

# shape = 21 gives each point a stroke independent of its fill, so mid-range
# values (grey fill) stay visible as an outlined ring on either page.
p <- ggplot(df, aes(x = .data[[SHAP_VALUE]], y = .data[[FEATURE]], fill = value_norm)) +
  geom_vline(xintercept = 0, color = INK_SOFT, linewidth = 0.5, linetype = "dashed") +
  geom_jitter(shape = 21, color = INK_SOFT, stroke = 0.25,
              height = 0.30, width = 0, size = 1.9, alpha = 0.55) +
  scale_fill_gradient2(
    low = SHAP_LOW, mid = DIV_MID_MARKS, high = SHAP_HIGH, midpoint = 0.5,
    breaks = c(0.06, 0.94), labels = c("Low", "High"),
    name = FEATURE_VALUE,
    guide = guide_colorbar(barheight = unit(3.4, "cm"), barwidth = unit(0.35, "cm"),
                           frame.colour = INK_SOFT, frame.linewidth = 0.3)
  ) +
  scale_x_continuous(labels = label_dollar(scale = 1e-3, suffix = "k")) +
  scale_y_discrete(labels = axis_labels) +
  labs(
    x = "SHAP Value (Impact on Predicted Price)",
    y = NULL,
    title = "shap-summary · r · ggplot2 · anyplot.ai"
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background     = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background    = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.y  = element_line(color = scales::alpha(INK, 0.18), linewidth = 0.6),
    panel.grid.major.x  = element_blank(),
    panel.grid.minor    = element_blank(),
    axis.title          = element_text(color = INK, size = 10),
    axis.text           = element_text(color = INK_SOFT, size = 8),
    axis.text.y         = element_text(color = INK, size = 9),
    axis.ticks          = element_blank(),
    plot.title          = element_text(color = INK, size = 12),
    legend.background   = element_rect(fill = ELEVATED_BG, color = NA),
    legend.text         = element_text(color = INK_SOFT, size = 8),
    legend.title        = element_text(color = INK, size = 10),
    legend.position     = "right",
    plot.margin         = margin(t = 10, r = 12, b = 8, l = 8)
  )

# --- Save --------------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)
