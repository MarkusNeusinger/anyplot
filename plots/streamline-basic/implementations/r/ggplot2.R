#' anyplot.ai
#' streamline-basic: Basic Streamline Plot
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 85/100 | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens
THEME    <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG  <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK      <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID     <- alpha(INK, 0.15)

# Imprint palette, continuous marks ramp (colored lines on the page)
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")
SEQ_MARKS <- if (THEME == "light") {
  list(colours = c("#009E73", "#024582", "#351E45"), values = c(0, 0.687, 1))
} else {
  list(colours = c("#6F7E20", "#009E73", "#CDD9FF"), values = c(0, 0.21, 1))
}

# Columns: set these to your table's column names
X_POS    <- "X Position"     # role: x
Y_POS    <- "Y Position"     # role: y
U_COMP   <- "Field u"        # role: u
V_COMP   <- "Field v"        # role: v
STRENGTH <- "Field strength" # derived below the Data block from u and v
LINE_ID  <- "Streamline"     # role: extra

# Data: replace this block with your own table, for example df <- read.csv("streamlines.csv", check.names = FALSE)
# Electric dipole: two opposite point charges. Streamlines are integrated (RK4)
# from rings around each charge, so field lines leave the positive charge and
# arrive at the negative one.
set.seed(42)
charges <- tibble::tibble(x = c(-1.2, 1.2), y = c(0, 0), q = c(1, -1))
softening <- 0.05  # avoids the 1/r^2 singularity at each charge

field_vec <- function(x, y) {
  dx <- x - charges$x
  dy <- y - charges$y
  r3 <- pmax(dx^2 + dy^2, softening^2)^1.5
  c(u = sum(charges$q * dx / r3), v = sum(charges$q * dy / r3))
}

unit_field <- function(x, y) {
  fv <- field_vec(x, y)
  speed <- sqrt(sum(fv^2))
  list(dir = fv / speed, speed = speed)
}

bound_y <- c(-2, 2)
bound_x <- bound_y * 8 / 4.5

n_seeds   <- 20
seed_r    <- 0.25
stop_r    <- 0.15
step_size <- 0.025
max_steps <- 500

# Half the lines run with the field from the positive charge (sign = 1); the
# rest are traced backwards from the negative charge (sign = -1).
angles <- seq(0, 2 * pi, length.out = n_seeds + 1)[1:n_seeds]
seeds <- dplyr::bind_rows(
  tibble::tibble(x0 = charges$x[1] + seed_r * cos(angles),
                 y0 = charges$y[1] + seed_r * sin(angles), sign = 1),
  tibble::tibble(x0 = charges$x[2] + seed_r * cos(angles),
                 y0 = charges$y[2] + seed_r * sin(angles), sign = -1)
)

rk4_step <- function(x, y, h, sign) {
  k1 <- sign * unit_field(x, y)$dir
  k2 <- sign * unit_field(x + h / 2 * k1[1], y + h / 2 * k1[2])$dir
  k3 <- sign * unit_field(x + h / 2 * k2[1], y + h / 2 * k2[2])$dir
  k4 <- sign * unit_field(x + h * k3[1], y + h * k3[2])$dir
  c(x + h / 6 * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1]),
    y + h / 6 * (k1[2] + 2 * k2[2] + 2 * k3[2] + k4[2]))
}

trace_streamline <- function(x0, y0, sid, sign) {
  xs <- numeric(max_steps)
  ys <- numeric(max_steps)
  us <- numeric(max_steps)
  vs <- numeric(max_steps)
  x <- x0
  y <- y0
  n <- 0
  for (i in seq_len(max_steps)) {
    if (x < bound_x[1] || x > bound_x[2] || y < bound_y[1] || y > bound_y[2]) break
    dmin <- min(sqrt((x - charges$x)^2 + (y - charges$y)^2))
    if (dmin < stop_r && i > 3) break
    n <- n + 1
    xs[n] <- x
    ys[n] <- y
    fv <- field_vec(x, y)
    us[n] <- fv[["u"]]
    vs[n] <- fv[["v"]]
    xy <- rk4_step(x, y, step_size, sign)
    x <- xy[1]
    y <- xy[2]
  }
  if (n == 0) return(NULL)
  tibble::tibble(id = sid, x = xs[1:n], y = ys[1:n], u = us[1:n], v = vs[1:n])
}

lines <- dplyr::bind_rows(
  lapply(seq_len(nrow(seeds)), function(i) {
    trace_streamline(seeds$x0[i], seeds$y0[i], i, seeds$sign[i])
  })
)
df <- tibble::tibble(
  !!LINE_ID  := lines$id,
  !!X_POS    := lines$x,
  !!Y_POS    := lines$y,
  !!U_COMP   := lines$u,
  !!V_COMP   := lines$v
)

# Plot: reads only df and the constants above
plot_title <- "Electric Field Around a Dipole · streamline-basic · r · ggplot2 · anyplot.ai"
title_fontsize <- max(8, round(12 * min(1, 67 / nchar(plot_title))))

# Field strength is the speed along each line, capped at its 90th percentile so
# the few points next to the charges do not wash out the color scale
speed <- sqrt(df[[U_COMP]]^2 + df[[V_COMP]]^2)
df[[STRENGTH]] <- pmin(speed, quantile(speed, 0.9, na.rm = TRUE))

p <- ggplot(df, aes(x = .data[[X_POS]], y = .data[[Y_POS]], group = .data[[LINE_ID]],
                    color = .data[[STRENGTH]], linewidth = .data[[STRENGTH]])) +
  geom_path(lineend = "round", alpha = 0.9) +
  scale_color_gradientn(colours = SEQ_MARKS$colours, values = SEQ_MARKS$values,
                        limits = c(0, max(df[[STRENGTH]], na.rm = TRUE))) +
  scale_linewidth(range = c(0.5, 1.3), guide = "none") +
  coord_equal(xlim = range(df[[X_POS]], na.rm = TRUE) * 1.04,
              ylim = range(df[[Y_POS]], na.rm = TRUE) * 1.04, expand = FALSE) +
  labs(title = plot_title, x = X_POS, y = Y_POS, color = STRENGTH) +
  theme_minimal(base_size = 7) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major  = element_line(color = GRID, linewidth = 0.15),
    panel.grid.minor  = element_blank(),
    axis.line         = element_line(color = INK_SOFT),
    axis.title        = element_text(color = INK, size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    plot.title        = element_text(color = INK, size = title_fontsize),
    legend.background = element_rect(fill = PAGE_BG, color = NA),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.title      = element_text(color = INK, size = 10)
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
