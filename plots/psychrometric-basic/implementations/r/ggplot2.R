#' anyplot.ai
#' psychrometric-basic: Psychrometric Chart for HVAC
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2027-01-02

library(ggplot2)
library(dplyr)
library(ragg)

# --- Theme tokens -----------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"
GRID        <- alpha(INK, 0.15)  # INK at 15 %, the style guide's grid tone

# Imprint palette — one hue per property family, semantically chosen
GREEN <- "#009E73"  # 1 — relative-humidity curves (saturation = hero series)
CYAN  <- "#2ABCCD"  # 6 — wet-bulb temperature (cool / wet association)
LAV   <- "#C475FD"  # 2 — constant-enthalpy lines
BLUE  <- "#4467A3"  # 3 — constant specific-volume lines
RED   <- "#AE3030"  # 5 — example HVAC process path (emphasis)
# text tints of the blue and red hues: the lines keep the Imprint hue, the small text on the dark page
# takes a lighter tint of it so that it reads easily
BLUE_TXT <- if (THEME == "light") BLUE else "#8FA9DC"
RED_TXT  <- if (THEME == "light") RED else "#E38080"

# --- Psychrometric model (ASHRAE, sea-level 101.325 kPa) --------------------
P_ATM <- 101.325                                              # kPa
p_ws  <- function(t) 0.61078 * exp(17.27 * t / (t + 237.3))   # sat. vapour pressure, kPa
W_of  <- function(t, rh) {                                    # humidity ratio, g/kg dry air
  pw <- rh * p_ws(t)
  1000 * 0.62198 * pw / (P_ATM - pw)
}

# Columns: set these to your table's column names
DRY_BULB <- "Dry-bulb temperature (°C)"               # role: dry_bulb_temp
HUMIDITY <- "Humidity ratio (g water / kg dry air)"   # role: humidity_ratio
FAMILY   <- "Property family"                         # role: wet_bulb_temp
LEVEL    <- "Level"                                   # role: relative_humidity

# Constants: chart window and the levels of each property family
T_RANGE   <- c(-10, 50)                 # °C
W_CEILING <- 30                         # g/kg, top of the chart
RH_LEVELS <- seq(10, 100, by = 10)      # %
WB_LEVELS <- seq(0, 30, by = 5)         # °C
H_LEVELS  <- seq(20, 95, by = 15)      # kJ/kg dry air
V_LEVELS  <- seq(0.78, 0.94, by = 0.02) # m³/kg dry air
COMFORT_T  <- c(20, 26)                 # °C
COMFORT_RH <- c(30, 60)                 # %
STATE_A <- c(t = 30, rh = 50)           # warm humid return air (°C, %)
STATE_B_T <- 13                         # °C, cooled supply air on the saturation curve

# Data: replace this block with your own table, for example df <- read.csv("psychro.csv", check.names = FALSE)
temps <- seq(T_RANGE[1], T_RANGE[2], by = 0.2)
curves <- function(family, level, t, w) {
  tibble::tibble(!!FAMILY := family, !!LEVEL := level, !!DRY_BULB := t, !!HUMIDITY := w)
}
df <- bind_rows(
  # relative-humidity curves, 100 % is the saturation boundary
  bind_rows(lapply(RH_LEVELS, function(rh) curves("rh", rh, temps, W_of(temps, rh / 100)))),
  # constant wet-bulb lines, from the wet-bulb temperature on the saturation curve to the right edge
  bind_rows(lapply(WB_LEVELS, function(twb) {
    tt <- seq(twb, T_RANGE[2], by = 0.2)
    ws <- W_of(twb, 1) / 1000
    w  <- ((2501 - 2.326 * twb) * ws - 1.006 * (tt - twb)) / (2501 + 1.86 * tt - 4.186 * twb)
    curves("wet_bulb", twb, tt, w * 1000)
  })),
  # constant-enthalpy lines
  bind_rows(lapply(H_LEVELS, function(h) {
    curves("enthalpy", h, temps, (h - 1.006 * temps) / (2501 + 1.86 * temps) * 1000)
  })),
  # constant specific-volume lines
  bind_rows(lapply(V_LEVELS, function(v) {
    w <- (v * P_ATM / (0.287042 * (temps + 273.15)) - 1) / 1.6078
    curves("volume", v, temps, w * 1000)
  }))
) |>
  # keep only the physical region: inside the chart box and at or below saturation
  filter(.data[[HUMIDITY]] >= 0, .data[[HUMIDITY]] <= W_CEILING,
         .data[[HUMIDITY]] <= W_of(.data[[DRY_BULB]], 1) + 1e-6) |>
  bind_rows(
    # comfort zone polygon, walked around its RH / temperature rectangle
    {
      ct <- c(seq(COMFORT_T[1], COMFORT_T[2], 0.25), rep(COMFORT_T[2], 16),
              seq(COMFORT_T[2], COMFORT_T[1], -0.25), rep(COMFORT_T[1], 16))
      cr <- c(rep(COMFORT_RH[1], 25), seq(COMFORT_RH[1], COMFORT_RH[2], 2),
              rep(COMFORT_RH[2], 25), seq(COMFORT_RH[2], COMFORT_RH[1], -2))
      curves("comfort", seq_along(ct), ct, W_of(ct, cr / 100))
    },
    # HVAC process: cooling and dehumidification from state A (1) to state B (2)
    curves("process", c(1, 2), c(STATE_A[["t"]], STATE_B_T),
           c(W_of(STATE_A[["t"]], STATE_A[["rh"]] / 100), W_of(STATE_B_T, 1)))
  )

# Plot: reads only df and the constants above
x_lo <- min(df[[DRY_BULB]]);  x_hi <- max(df[[DRY_BULB]])
y_hi <- max(df[[HUMIDITY]])
of <- function(fam) filter(df, .data[[FAMILY]] == fam)
rh_all   <- of("rh")
sat_df   <- filter(rh_all, .data[[LEVEL]] == max(.data[[LEVEL]]))
rh_minor <- filter(rh_all, .data[[LEVEL]] < max(.data[[LEVEL]]))
comfort  <- of("comfort")
process  <- of("process")

# line-end label anchors: right end for RH and volume, left end for wet-bulb and enthalpy
left_end <- function(d) {
  d |> group_by(.data[[LEVEL]]) |> slice(which.min(.data[[DRY_BULB]])) |> ungroup()
}
right_end <- function(d) {
  d |> group_by(.data[[LEVEL]]) |> slice(which.max(.data[[DRY_BULB]])) |> ungroup()
}
# RH labels sit on their own curve, below the chart top; every second level a bit lower
# so that the labels of converging curves stand at different heights
rh_lab <- rh_minor |>
  filter(.data[[HUMIDITY]] <= 0.93 * y_hi - ifelse(.data[[LEVEL]] %% 20 == 0, 0.09 * y_hi, 0)) |>
  right_end()
wb_lab <- left_end(of("wet_bulb"))
h_lab  <- left_end(of("enthalpy"))
v_lab  <- right_end(of("volume"))

# direct label for the saturation curve, placed along it at 11.5 % of the chart width
x_sat <- x_lo + 0.115 * (x_hi - x_lo)
y_sat <- approx(sat_df[[DRY_BULB]], sat_df[[HUMIDITY]], xout = x_sat)$y

# family descriptors stacked top-left
x_desc <- x_lo + 0.017 * (x_hi - x_lo)
y_desc <- y_hi - c(0.057, 0.113, 0.17, 0.227) * y_hi

p <- ggplot() +
  # comfort zone
  geom_polygon(data = comfort, aes(.data[[DRY_BULB]], .data[[HUMIDITY]]),
               fill = INK_MUTED, alpha = 0.16, color = NA) +
  # specific-volume lines (steep, dotted)
  geom_line(data = of("volume"), aes(.data[[DRY_BULB]], .data[[HUMIDITY]], group = .data[[LEVEL]]),
            color = BLUE, linewidth = 0.65, linetype = "dotted") +
  # enthalpy lines (oblique, dashed)
  geom_line(data = of("enthalpy"), aes(.data[[DRY_BULB]], .data[[HUMIDITY]], group = .data[[LEVEL]]),
            color = LAV, linewidth = 0.5, linetype = "22") +
  # wet-bulb lines (diagonal, dashed)
  geom_line(data = of("wet_bulb"), aes(.data[[DRY_BULB]], .data[[HUMIDITY]], group = .data[[LEVEL]]),
            color = CYAN, linewidth = 0.5, linetype = "longdash") +
  # relative-humidity curves
  geom_line(data = rh_minor, aes(.data[[DRY_BULB]], .data[[HUMIDITY]], group = .data[[LEVEL]]),
            color = GREEN, linewidth = 0.55, alpha = 0.65) +
  # saturation curve (100 % RH) — the hero boundary
  geom_line(data = sat_df, aes(.data[[DRY_BULB]], .data[[HUMIDITY]]),
            color = GREEN, linewidth = 1.5) +
  # comfort outline + label
  geom_path(data = comfort, aes(.data[[DRY_BULB]], .data[[HUMIDITY]]),
            color = INK_SOFT, linewidth = 0.5, linetype = "dashed") +
  annotate("text", x = mean(COMFORT_T), y = mean(comfort[[HUMIDITY]]), label = "Comfort\nzone",
           color = INK, size = 2.7, lineheight = 0.9, fontface = "bold") +
  # process path A -> B
  geom_segment(aes(x = process[[DRY_BULB]][1], y = process[[HUMIDITY]][1],
                   xend = process[[DRY_BULB]][2], yend = process[[HUMIDITY]][2]),
               color = RED, linewidth = 1.1,
               arrow = arrow(length = unit(0.16, "in"), type = "closed")) +
  geom_point(data = process, aes(.data[[DRY_BULB]], .data[[HUMIDITY]]), color = RED, size = 2.6) +
  geom_text(data = process, aes(.data[[DRY_BULB]], .data[[HUMIDITY]], label = c("A", "B")),
            color = RED_TXT, size = 3.1, fontface = "bold", hjust = c(-0.6, 0.5), vjust = c(1.6, 2.2)) +
  geom_label(data = process[1, ], aes(.data[[DRY_BULB]] + 0.5, .data[[HUMIDITY]] + 1.2),
             label = "Cooling &\ndehumidification", color = RED_TXT, fill = PAGE_BG, border.colour = NA,
             label.padding = unit(0.1, "lines"), size = 2.6, hjust = 0, vjust = 0.5,
             lineheight = 0.9, fontface = "bold") +
  # direct line labels
  geom_label(data = rh_lab, aes(.data[[DRY_BULB]], .data[[HUMIDITY]], label = paste0(.data[[LEVEL]], "%")),
             color = GREEN, fill = PAGE_BG, border.colour = NA, label.padding = unit(0.08, "lines"),
             size = 2.5, fontface = "bold") +
  annotate("text", x = x_sat, y = y_sat + 1.5, label = "Saturation (100% RH)",
           color = GREEN, size = 2.8, hjust = 0.5, vjust = 0.5, fontface = "bold", angle = 10) +
  geom_text(data = wb_lab, aes(.data[[DRY_BULB]], .data[[HUMIDITY]], label = .data[[LEVEL]]),
            color = CYAN, size = 2.7, hjust = 1.3, vjust = 0.3) +
  geom_text(data = h_lab, aes(.data[[DRY_BULB]], .data[[HUMIDITY]], label = .data[[LEVEL]]),
            color = LAV, size = 2.7, hjust = 1.3, vjust = -0.6) +
  geom_text(data = v_lab, aes(.data[[DRY_BULB]], .data[[HUMIDITY]], label = sprintf("%.2f", .data[[LEVEL]])),
            color = BLUE_TXT, size = 2.7, hjust = -0.1, vjust = -0.5) +
  # family descriptors (direct, colour-keyed)
  annotate("text", x = x_desc, y = y_desc[1], label = "Relative humidity",
           color = GREEN, size = 2.9, hjust = 0, fontface = "bold") +
  annotate("text", x = x_desc, y = y_desc[2], label = "Wet-bulb temperature (°C)",
           color = CYAN, size = 2.9, hjust = 0, fontface = "bold") +
  annotate("text", x = x_desc, y = y_desc[3], label = "Enthalpy (kJ/kg)",
           color = LAV, size = 2.9, hjust = 0, fontface = "bold") +
  annotate("text", x = x_desc, y = y_desc[4], label = "Specific volume (m³/kg)",
           color = BLUE_TXT, size = 2.9, hjust = 0, fontface = "bold") +
  scale_x_continuous(breaks = scales::breaks_width(5),
                     expand = expansion(mult = c(0.01, 0.04))) +
  scale_y_continuous(position = "right", breaks = scales::breaks_width(5),
                     expand = expansion(mult = c(0.0, 0.02))) +
  coord_cartesian(xlim = c(x_lo, x_hi), ylim = c(0, y_hi)) +
  labs(
    title = "psychrometric-basic · r · ggplot2 · anyplot.ai",
    subtitle = "Moist-air properties at sea level (101.325 kPa)",
    x = DRY_BULB,
    y = HUMIDITY
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background  = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major = element_line(color = GRID, linewidth = 0.3),
    panel.grid.minor = element_blank(),
    panel.border     = element_rect(color = INK_SOFT, fill = NA, linewidth = 0.4),
    axis.title       = element_text(color = INK, size = 10),
    axis.title.x     = element_text(margin = margin(t = 4)),
    axis.title.y.right = element_text(margin = margin(l = 6), angle = 90),
    axis.text        = element_text(color = INK_SOFT, size = 8),
    axis.ticks       = element_line(color = INK_SOFT, linewidth = 0.3),
    plot.title       = element_text(color = INK, size = 12, face = "bold"),
    plot.subtitle    = element_text(color = INK_SOFT, size = 9),
    plot.margin      = margin(10, 12, 8, 12)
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
