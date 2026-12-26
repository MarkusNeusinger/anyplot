#' anyplot.ai
#' heatmap-calendar: Basic Calendar Heatmap
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 88/100 | Updated: 2026-12-26

library(ggplot2)
library(dplyr)
library(tibble)
library(ragg)

# --- Theme tokens ------------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Imprint sequential ramp for filled cells ("fields" stops, per theme)
SEQ_FIELDS <- if (THEME == "light") {
  list(colours = c("#66E2B2", "#009E73", "#024582", "#351E45"), values = c(0, 0.369, 0.803, 1))
} else {
  list(colours = c("#404C02", "#009E73", "#CDD9FF"), values = c(0, 0.487, 1))
}

# Columns: set these to your table's column names
DATE   <- "Date"                         # role: date
POLLEN <- "Grass pollen (grains per m³)" # role: value

# Data: replace this block with your own table, for example df <- read.csv("pollen.csv", check.names = FALSE)
set.seed(42)
dates <- seq(as.Date("2025-01-01"), as.Date("2025-12-31"), by = "day")
doy <- as.integer(format(dates, "%j"))
month_num <- as.integer(format(dates, "%m"))
# Season peaks in early June and fades toward April and September; none from October to March
season <- 125 * exp(-0.5 * ((doy - 155) / 30)^2)
rainy <- runif(length(dates)) < 0.28 # rain washes pollen out of the air
pollen <- season * rlnorm(length(dates), sdlog = 0.3) * ifelse(rainy, 0.12, 1)
pollen <- as.integer(pmin(200, round(pollen)))
pollen[month_num >= 10 | month_num <= 3] <- 0L
# Two gaps of 3 and 4 days when the sampler was offline
pollen[dates %in% (as.Date("2025-05-12") + 0:2)] <- NA_integer_
pollen[dates %in% (as.Date("2025-07-21") + 0:3)] <- NA_integer_
df <- tibble::tibble(
  !!DATE   := dates,
  !!POLLEN := pollen
)

# Plot: reads only df and the constants above
# Calendar position of each day: weekday row, week-in-month column, one block per month
day_labels <- c("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
bin_labels <- c("0", "1–9", "10–29", "30–49", "50–149", "150+", "no data")
month_key  <- sort(unique(format(df[[DATE]], "%Y-%m")))
cal <- tibble(
  date = df[[DATE]],
  value = df[[POLLEN]],
  block = factor(format(df[[DATE]], "%Y-%m"), levels = month_key,
                 labels = format(as.Date(paste0(month_key, "-01")), "%b %Y")),
  day_of_month = as.integer(format(df[[DATE]], "%d")),
  weekday_num = as.integer(format(df[[DATE]], "%u"))
) %>%
  mutate(
    day_label = factor(day_labels[weekday_num], levels = rev(day_labels)),
    week_in_month = (day_of_month - 1 + (weekday_num - day_of_month) %% 7) %/% 7 + 1,
    bin = cut(value, breaks = c(-Inf, 0, 9, 29, 49, 149, Inf), labels = bin_labels[1:6]),
    bin = factor(ifelse(is.na(value), "no data", as.character(bin)), levels = bin_labels)
  )
n_weeks <- max(cal$week_in_month)

# Five even steps of the Imprint fields ramp; zero gets a pale neutral, missing days an outline only
ZERO_FILL <- if (THEME == "light") "#E4E1D5" else "#3A3935"
steps <- scales::gradient_n_pal(SEQ_FIELDS$colours, SEQ_FIELDS$values)(seq(0, 1, length.out = 5))
bin_fill   <- setNames(c(ZERO_FILL, steps, "transparent"), bin_labels)
bin_border <- setNames(c(rep("transparent", 6), INK_MUTED), bin_labels)

title_str <- "heatmap-calendar · r · ggplot2 · anyplot.ai"

p <- ggplot(cal, aes(x = week_in_month, y = day_label, fill = bin, colour = bin)) +
  geom_tile(width = 0.9, height = 0.9, linewidth = 0.45) +
  scale_fill_manual(values = bin_fill, limits = bin_labels, drop = FALSE, name = POLLEN) +
  scale_colour_manual(values = bin_border, limits = bin_labels, drop = FALSE, name = POLLEN) +
  scale_x_continuous(breaks = NULL, limits = c(0.5, n_weeks + 0.5), expand = expansion(0)) +
  scale_y_discrete(drop = FALSE, expand = expansion(add = 0.5)) +
  guides(fill = guide_legend(nrow = 1, byrow = TRUE),
         colour = guide_legend(nrow = 1, byrow = TRUE)) +
  facet_wrap(~block, ncol = 4) +
  labs(title = title_str, x = NULL, y = NULL) +
  theme_minimal(base_size = 8) +
  theme(
    aspect.ratio      = 7 / n_weeks,
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid        = element_blank(),
    panel.spacing.x   = unit(0.5, "lines"),
    panel.spacing.y   = unit(0.6, "lines"),
    axis.ticks        = element_blank(),
    axis.text.y       = element_text(color = INK_SOFT, size = 8),
    strip.background  = element_rect(fill = ELEVATED_BG, color = NA),
    strip.text        = element_text(color = INK, size = 10, face = "bold"),
    plot.title        = element_text(color = INK, size = 13, face = "bold", hjust = 0),
    legend.position   = "bottom",
    legend.title.position = "top",
    legend.background = element_rect(fill = PAGE_BG, color = NA),
    legend.text       = element_text(color = INK_SOFT, size = 9),
    legend.title      = element_text(color = INK, size = 10),
    legend.key.size   = unit(1.2, "lines"),
    legend.key.spacing.x = unit(0.6, "lines"),
    plot.margin       = margin(t = 8, r = 8, b = 6, l = 6)
  )

# Save
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)
