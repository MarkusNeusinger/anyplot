#' anyplot.ai
#' ice-basic: Individual Conditional Expectation (ICE) Plot
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 85/100 | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(scales)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
OBSERVATION  <- "Observation"                 # role: observation_id
FEATURE      <- "Home size (sq ft)"           # role: feature_value
PREDICTION   <- "Predicted sale price"        # role: prediction
HOUSE_AGE    <- "House age"                   # role: extra
OBSERVED_SQFT <- "Observed home size (sq ft)" # role: extra

# Data: replace this block with your own table, for example df <- read.csv("ice.csv", check.names = FALSE)
# ICE curves from a house-price model: predicted sale price as home size varies,
# one curve per house. Two age cohorts reveal a feature interaction: older homes
# plateau above a size threshold, newer homes keep climbing.
set.seed(42)
n_houses <- 100
n_grid <- 70

age_levels <- c("Newer build (<15 yr)", "Older build (15+ yr)")
house_age <- factor(
  sample(age_levels, n_houses, replace = TRUE, prob = c(0.45, 0.55)),
  levels = age_levels
)
sqft_grid <- seq(800, 3500, length.out = n_grid)

base_price       <- rnorm(n_houses, mean = 180000, sd = 22000)
price_per_sqft   <- ifelse(house_age == age_levels[1],
                           rnorm(n_houses, mean = 148, sd = 14),
                           rnorm(n_houses, mean = 96, sd = 18))
plateau_sqft     <- ifelse(house_age == age_levels[2],
                           rnorm(n_houses, mean = 2200, sd = 150), Inf)
wiggle_amplitude <- rnorm(n_houses, mean = 0, sd = 9000)
wiggle_phase     <- runif(n_houses, 0, 2 * pi)
observed_sqft    <- pmin(pmax(rnorm(n_houses, 1900, 480), 800), 3500)

id <- rep(seq_len(n_houses), each = n_grid)
sqft <- rep(sqft_grid, times = n_houses)
effective_sqft <- pmin(sqft, plateau_sqft[id]) + 0.18 * pmax(sqft - plateau_sqft[id], 0)

df <- tibble::tibble(
  !!OBSERVATION   := id,
  !!FEATURE       := sqft,
  !!PREDICTION    := base_price[id] + price_per_sqft[id] * effective_sqft +
    wiggle_amplitude[id] * sin(sqft / 650 + wiggle_phase[id]),
  !!HOUSE_AGE     := house_age[id],
  !!OBSERVED_SQFT := observed_sqft[id]
)

# Plot: reads only df and the constants above
pdp_df <- df |>
  group_by(.data[[FEATURE]]) |>
  summarize(!!PREDICTION := mean(.data[[PREDICTION]]), .groups = "drop")

rug_df <- df |> distinct(.data[[OBSERVATION]], .data[[OBSERVED_SQFT]])

p <- ggplot() +
  geom_line(
    data = df,
    aes(x = .data[[FEATURE]], y = .data[[PREDICTION]],
        group = .data[[OBSERVATION]], color = .data[[HOUSE_AGE]]),
    alpha = 0.12, linewidth = 0.35
  ) +
  geom_rug(
    data = rug_df,
    aes(x = .data[[OBSERVED_SQFT]]),
    sides = "b", color = INK_SOFT, alpha = 0.35, linewidth = 0.3
  ) +
  geom_line(
    data = pdp_df,
    aes(x = .data[[FEATURE]], y = .data[[PREDICTION]]),
    color = INK, linewidth = 1.6
  ) +
  scale_color_manual(values = rep_len(IMPRINT_PALETTE, n_distinct(df[[HOUSE_AGE]]))) +
  scale_y_continuous(labels = label_dollar(scale = 1e-3, suffix = "K")) +
  guides(color = guide_legend(override.aes = list(alpha = 1, linewidth = 2))) +
  labs(
    title = "ice-basic · r · ggplot2 · anyplot.ai",
    x = FEATURE,
    y = PREDICTION,
    color = HOUSE_AGE
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.x = element_blank(),
    panel.grid.minor   = element_blank(),
    panel.grid.major.y = element_line(color = GRID, linewidth = 0.3),
    axis.line          = element_line(color = INK_SOFT),
    axis.title         = element_text(color = INK, size = 10),
    axis.text          = element_text(color = INK_SOFT, size = 8),
    plot.title         = element_text(color = INK, size = 12),
    legend.background  = element_rect(fill = ELEVATED_BG, color = NA),
    legend.key         = element_blank(),
    legend.text        = element_text(color = INK_SOFT, size = 8),
    legend.title       = element_text(color = INK, size = 10)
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
