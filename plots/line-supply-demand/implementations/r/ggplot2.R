#' anyplot.ai
#' line-supply-demand: Supply and Demand Diagram with Market Equilibrium and Surplus Areas
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 86/100 | Created: 2026-12-24

library(ggplot2)
library(dplyr)
library(scales)
library(ragg)

# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.12)

# Imprint palette: demand takes position 1, supply position 2
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
SURPLUS_UNIT <- "thousand dollars per week"  # price unit times quantity unit
trapz <- function(x, y) sum(diff(x) * (head(y, -1) + tail(y, -1)) / 2)
unit_of <- function(name) if (grepl("\\(", name)) sub(".*\\((.*)\\).*", "\\1", name) else ""
sig3 <- function(x) format(signif(x, 3), big.mark = ",", trim = TRUE)

# Columns: set these to your table's column names
CURVE    <- "Curve"                                 # role: curve
QUANTITY <- "Quantity (thousand passes per week)"  # role: quantity
PRICE    <- "Price (dollars per pass)"             # role: price

# Data: replace this block with your own table, for example df <- read.csv("market.csv", check.names = FALSE)
passes <- seq(0, 40, by = 0.25)
df <- tibble::tibble(
  !!CURVE    := rep(c("Demand", "Supply"), each = length(passes)),
  !!QUANTITY := rep(passes, times = 2),
  !!PRICE    := c(
    120 - 3.5 * passes + 0.035 * passes^2,  # weekend skiers, fewer at higher day-pass prices
    18 + 0.9 * passes + 0.01 * passes^2     # lift operators, rising staffing and grooming costs
  )
)

# Plot: reads only df and the constants above
df <- df |> mutate(!!CURVE := factor(.data[[CURVE]], levels = unique(.data[[CURVE]])))
curve_names <- levels(df[[CURVE]])

curve_xy <- function(name) {
  d <- df[df[[CURVE]] %in% name & !is.na(df[[QUANTITY]]) & !is.na(df[[PRICE]]), ]
  d <- d[order(d[[QUANTITY]]), ]
  list(q = d[[QUANTITY]], p = d[[PRICE]])
}
curves <- lapply(curve_names, curve_xy)
falling <- vapply(curves, \(cv) isTRUE(tail(cv$p, 1) < cv$p[1]), logical(1))
curve_colors <- setNames(ifelse(falling, IMPRINT_PALETTE[1], IMPRINT_PALETTE[2]), curve_names)

# Equilibrium: first crossing of the demand curve (falling) with the supply curve (rising)
crossing <- function(dem, sup) {
  q <- sort(unique(c(dem$q, sup$q)))
  gap <- approx(dem$q, dem$p, q)$y - approx(sup$q, sup$p, q)$y
  q <- q[!is.na(gap)]
  gap <- gap[!is.na(gap)]
  i <- which(head(gap, -1) > 0 & tail(gap, -1) <= 0)[1]
  if (is.na(i)) return(NULL)
  q_eq <- q[i] - gap[i] * (q[i + 1] - q[i]) / (gap[i + 1] - gap[i])
  c(q = q_eq, p = approx(sup$q, sup$p, q_eq)$y)
}
dem <- if (any(falling)) curves[[which(falling)[1]]] else NULL
sup <- if (any(!falling)) curves[[which(!falling)[1]]] else NULL
eq <- if (!is.null(dem) && !is.null(sup)) crossing(dem, sup) else NULL

q_max <- max(df[[QUANTITY]], na.rm = TRUE)
p_max <- max(df[[PRICE]], na.rm = TRUE)
ends <- df |>
  filter(!is.na(.data[[PRICE]]), !is.na(.data[[QUANTITY]])) |>
  group_by(.data[[CURVE]]) |>
  slice_max(.data[[QUANTITY]], n = 1, with_ties = FALSE) |>
  ungroup()

p <- ggplot(df, aes(x = .data[[QUANTITY]], y = .data[[PRICE]], color = .data[[CURVE]]))

if (!is.null(eq)) {
  q_eq <- eq[["q"]]
  p_eq <- eq[["p"]]
  dem_in <- dem$q < q_eq
  sup_in <- sup$q < q_eq
  cs_q <- c(dem$q[dem_in], q_eq)
  cs_p <- c(dem$p[dem_in], p_eq)
  ps_q <- c(sup$q[sup_in], q_eq)
  ps_p <- c(sup$p[sup_in], p_eq)
  consumer_surplus <- trapz(cs_q, cs_p - p_eq)
  producer_surplus <- trapz(ps_q, p_eq - ps_p)
  surplus <- tibble::tibble(
    q = c(min(cs_q), cs_q, min(ps_q), ps_q),
    p = c(p_eq, cs_p, p_eq, ps_p),
    side = rep(c("buyers", "sellers"), c(length(cs_q) + 1, length(ps_q) + 1))
  )
  # Label anchors: a third of the way to the equilibrium, inside each area
  q_lab <- q_eq / 3
  cs_lab <- p_eq + 0.5 * (approx(dem$q, dem$p, q_lab)$y - p_eq)
  ps_lab <- p_eq - 0.4 * (p_eq - approx(sup$q, sup$p, q_lab)$y)

  p <- p +
    geom_polygon(
      data = surplus, aes(x = q, y = p, fill = side), inherit.aes = FALSE, alpha = 0.22, color = NA
    ) +
    scale_fill_manual(values = c(buyers = IMPRINT_PALETTE[1], sellers = IMPRINT_PALETTE[2]), guide = "none") +
    annotate(
      "segment", x = c(q_eq, 0), xend = c(q_eq, q_eq), y = c(0, p_eq), yend = c(p_eq, p_eq),
      color = INK_SOFT, linetype = "dashed", linewidth = 0.55
    ) +
    annotate(
      "text", x = q_lab, y = c(cs_lab, ps_lab), color = INK, size = 3.1, lineheight = 0.95,
      label = c(
        sprintf("Consumer surplus\n%s %s", sig3(consumer_surplus), SURPLUS_UNIT),
        sprintf("Producer surplus\n%s %s", sig3(producer_surplus), SURPLUS_UNIT)
      )
    ) +
    annotate(
      "text", x = q_max * 0.008, y = p_eq, hjust = 0, vjust = -0.5, color = INK, size = 2.9,
      label = sprintf("Equilibrium price: %s %s", sig3(p_eq), unit_of(PRICE))
    ) +
    annotate(
      "text", x = q_eq - q_max * 0.008, y = p_max * 0.012, hjust = 1, vjust = 0, color = INK, size = 2.9,
      label = sprintf("Equilibrium quantity: %s %s", sig3(q_eq), unit_of(QUANTITY))
    )
}

p <- p +
  geom_line(linewidth = 1.5, lineend = "round") +
  geom_text(
    data = ends, aes(label = .data[[CURVE]]), hjust = 0, nudge_x = q_max * 0.012,
    size = 3.4, fontface = "bold", show.legend = FALSE
  ) +
  scale_color_manual(values = curve_colors, guide = "none") +
  scale_x_continuous(breaks = breaks_pretty(n = 8)) +
  scale_y_continuous(breaks = breaks_pretty(n = 7)) +
  coord_cartesian(xlim = c(0, q_max), ylim = c(0, p_max * 1.06), expand = FALSE, clip = "off")

if (!is.null(eq)) {
  p <- p +
    annotate("point", x = q_eq, y = p_eq, shape = 21, size = 4.2, fill = INK, color = PAGE_BG, stroke = 1.1)
}

title <- "Weekend Ski Day Passes · line-supply-demand · r · ggplot2 · anyplot.ai"

p <- p +
  labs(x = QUANTITY, y = PRICE, title = title) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background  = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major = element_line(color = GRID, linewidth = 0.3),
    panel.grid.major.x = element_blank(),
    panel.grid.minor = element_blank(),
    axis.line        = element_line(color = INK_SOFT, linewidth = 0.4),
    axis.title       = element_text(color = INK, size = 10),
    axis.title.x     = element_text(margin = margin(t = 8)),
    axis.title.y     = element_text(margin = margin(r = 8)),
    axis.text        = element_text(color = INK_SOFT, size = 8),
    plot.title       = element_text(color = INK, size = round(12 * min(1, 67 / nchar(title))), face = "bold"),
    plot.margin      = margin(t = 14, r = 70, b = 12, l = 14)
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
