#' anyplot.ai
#' chernoff-basic: Chernoff Faces for Multivariate Data
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(tibble)
library(scales)
library(ragg)

# --- Theme tokens ------------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
CAR   <- "Car"                          # role: observation_id
CYL   <- "Cylinders"                    # role: extra
VARIABLES <- c(                         # role: variable_
  "Fuel economy (mpg)", "Quarter-mile time (s)", "Power (hp)", "Weight (1000 lb)",
  "Displacement (cu in)", "Rear axle ratio", "Carburetors"
)

# Data: replace this block with your own table, for example df <- read.csv("cars.csv", check.names = FALSE)
set.seed(42)
cars <- c(
  "Mazda RX4", "Datsun 710", "Hornet Sportabout", "Duster 360",
  "Merc 240D", "Merc 280", "Cadillac Fleetwood", "Fiat 128",
  "Honda Civic", "Toyota Corolla", "Dodge Challenger", "Camaro Z28",
  "Porsche 914-2", "Ferrari Dino", "Volvo 142E"
)
df <- tibble::rownames_to_column(mtcars, CAR) |>
  dplyr::filter(.data[[CAR]] %in% cars) |>
  dplyr::select(all_of(c(CAR, "cyl", "mpg", "qsec", "hp", "wt", "disp", "drat", "carb"))) |>
  rlang::set_names(c(CAR, CYL, VARIABLES)) |>
  tibble::as_tibble()

# Plot: reads only df and the constants above
MPG <- VARIABLES[1]; QSEC <- VARIABLES[2]; HP <- VARIABLES[3]; WT <- VARIABLES[4]
DISP <- VARIABLES[5]; DRAT <- VARIABLES[6]; CARB <- VARIABLES[7]
faces <- df |>
  mutate(
    car       = factor(.data[[CAR]], levels = unique(.data[[CAR]])),
    cyl_group = factor(paste(.data[[CYL]], "cyl"), levels = paste(sort(unique(.data[[CYL]])), "cyl")),
    # Each variable is rescaled onto its own facial-feature range
    face_width  = rescale(.data[[MPG]],  to = c(0.65, 1.05)),
    eye_size    = rescale(.data[[QSEC]], to = c(0.05, 0.12)),
    eye_spacing = rescale(.data[[HP]],   to = c(0.22, 0.42)),
    brow_slant  = rescale(.data[[WT]],   to = c(20, -20)),
    nose_length = rescale(.data[[DISP]], to = c(0.14, 0.32)),
    mouth_curve = rescale(.data[[DRAT]], to = c(-1, 1)),
    mouth_width = rescale(.data[[CARB]], to = c(0.30, 0.50))
  )

# --- Facial-feature geometry helpers ------------------------------------------
ellipse_pts <- function(cx, cy, rx, ry, n = 60) {
  t <- seq(0, 2 * pi, length.out = n)
  tibble(x = cx + rx * cos(t), y = cy + ry * sin(t))
}

mouth_pts <- function(cx, cy, half_width, curvature, amp = 0.14, n = 24) {
  t <- seq(-1, 1, length.out = n)
  tibble(x = cx + t * half_width, y = cy + curvature * amp * (t^2 - 1))
}

# --- Build one face's geometry per row, then stack into shared layers ---------
n_faces   <- nrow(faces)
brow_half <- 0.11
eye_y     <- 0.18

outline_list  <- vector("list", n_faces)
eyes_list     <- vector("list", n_faces)
pupils_list   <- vector("list", n_faces)
eyebrows_list <- vector("list", n_faces)
nose_list     <- vector("list", n_faces)
mouth_list    <- vector("list", n_faces)

for (i in seq_len(n_faces)) {
  row <- faces[i, ]

  outline_list[[i]] <- bind_cols(
    car = row$car, cyl_group = row$cyl_group,
    ellipse_pts(0, 0, row$face_width, 0.85)
  )

  eyes_list[[i]] <- bind_rows(
    bind_cols(car = row$car, side = "left",
              ellipse_pts(-row$eye_spacing, eye_y, row$eye_size, row$eye_size, n = 28)),
    bind_cols(car = row$car, side = "right",
              ellipse_pts( row$eye_spacing, eye_y, row$eye_size, row$eye_size, n = 28))
  )

  pupils_list[[i]] <- bind_rows(
    bind_cols(car = row$car, side = "left",
              ellipse_pts(-row$eye_spacing, eye_y, 0.45 * row$eye_size, 0.45 * row$eye_size, n = 20)),
    bind_cols(car = row$car, side = "right",
              ellipse_pts( row$eye_spacing, eye_y, 0.45 * row$eye_size, 0.45 * row$eye_size, n = 20))
  )

  slant  <- row$brow_slant * pi / 180
  dy     <- brow_half * tan(slant)
  brow_y <- eye_y + row$eye_size + 0.07
  eyebrows_list[[i]] <- tibble(
    car  = row$car,
    x    = c(-row$eye_spacing - brow_half, row$eye_spacing - brow_half),
    xend = c(-row$eye_spacing + brow_half, row$eye_spacing + brow_half),
    y    = c(brow_y - dy, brow_y + dy),
    yend = c(brow_y + dy, brow_y - dy)
  )

  nose_list[[i]] <- tibble(
    car = row$car, x = 0, xend = 0,
    y = -0.02, yend = -0.02 - row$nose_length
  )

  mouth_list[[i]] <- bind_cols(
    car = row$car,
    mouth_pts(0, -0.55, row$mouth_width / 2, row$mouth_curve)
  )
}

outline_df  <- bind_rows(outline_list)
eyes_df     <- bind_rows(eyes_list)
pupils_df   <- bind_rows(pupils_list)
eyebrows_df <- bind_rows(eyebrows_list)
nose_df     <- bind_rows(nose_list)
mouth_df    <- bind_rows(mouth_list)

title_text     <- "Car Performance Profiles · chernoff-basic · r · ggplot2 · anyplot.ai"
title_fontsize <- round(12 * min(1, 67 / nchar(title_text)))
# Key: which variable drives which facial feature
key_text <- paste0(
  "Key: face width = ", MPG, " · eye size = ", QSEC, " · eye spacing = ", HP, "\n",
  "eyebrow slant = ", WT, " (heavier = frown) · nose length = ", DISP, "\n",
  "mouth curve = ", DRAT, " · mouth width = ", CARB
)

p <- ggplot() +
  geom_polygon(data = outline_df, aes(x, y, group = car, fill = cyl_group),
               color = INK_SOFT, linewidth = 0.35) +
  geom_polygon(data = eyes_df, aes(x, y, group = interaction(car, side)),
               fill = PAGE_BG, color = INK, linewidth = 0.35) +
  geom_polygon(data = pupils_df, aes(x, y, group = interaction(car, side)),
               fill = INK, color = NA) +
  geom_segment(data = eyebrows_df, aes(x = x, xend = xend, y = y, yend = yend),
               color = INK, linewidth = 0.9, lineend = "round") +
  geom_segment(data = nose_df, aes(x = x, xend = xend, y = y, yend = yend),
               color = INK, linewidth = 0.7, lineend = "round") +
  geom_path(data = mouth_df, aes(x, y, group = car),
            color = INK, linewidth = 0.9, lineend = "round") +
  scale_fill_manual(values = rep_len(IMPRINT_PALETTE, nlevels(faces$cyl_group)), name = CYL) +
  coord_equal(xlim = c(-1.15, 1.15), ylim = c(-1.05, 1.05), expand = FALSE) +
  facet_wrap(~ car, ncol = 5, labeller = label_wrap_gen(width = 11)) +
  labs(title = title_text, caption = key_text) +
  theme_void(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.spacing     = unit(1.2, "lines"),
    plot.title        = element_text(color = INK, size = title_fontsize, hjust = 0.5,
                                      margin = margin(b = 14)),
    strip.text        = element_text(color = INK_SOFT, size = 9, lineheight = 0.9,
                                      margin = margin(b = 4)),
    legend.position    = "bottom",
    legend.title       = element_text(color = INK, size = 10),
    legend.text        = element_text(color = INK_SOFT, size = 9),
    legend.background  = element_rect(fill = PAGE_BG, color = NA),
    legend.key         = element_rect(fill = PAGE_BG, color = NA),
    plot.caption       = element_text(color = INK_SOFT, size = 8, hjust = 0.5,
                                      lineheight = 1.1, margin = margin(t = 8)),
    plot.margin        = margin(20, 24, 20, 24)
  )

# --- Save ------------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)
