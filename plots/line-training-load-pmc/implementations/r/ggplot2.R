#' anyplot.ai
#' line-training-load-pmc: Training Load Performance Management Chart
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2027-01-02

library(ggplot2)
library(ragg)

set.seed(42)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"
GRID_COLOR  <- adjustcolor(INK, alpha.f = 0.12)

# Imprint palette — hybrid-v3 canonical order
IMPRINT_PALETTE <- c(
  "#009E73",  # 1 — brand green (CTL / Fitness)
  "#C475FD",  # 2 — lavender (ATL / Fatigue)
  "#4467A3",  # 3 — blue (positive TSB / Fresh)
  "#BD8233",  # 4 — ochre
  "#AE3030"   # 5 — matte red (negative TSB / Fatigued)
)

# Constants
STRIP_MID  <- -30  # primary-axis value where Form (TSB) = 0 sits, in the strip below the load zero
STRIP_HALF <- 20   # half-height of the form strip in primary-axis units
RIBBON_ALPHA <- 0.45

# Columns: set these to your table's column names
DATE <- "Date"                              # role: date
TSS  <- "Training stress score (TSS)"       # role: tss
CTL  <- "Chronic training load (CTL)"       # role: ctl
ATL  <- "Acute training load (ATL)"         # role: atl
TSB  <- "Training stress balance (TSB)"     # role: tsb

# Data: replace this block with your own table, for example df <- read.csv("pmc.csv", check.names = FALSE)
# 180-day cyclist build season (Jan-Jul 2024)
set.seed(42)
n_days <- 180
dates  <- seq(as.Date("2024-01-15"), by = "day", length.out = n_days)

# Daily TSS with phased training structure
tss_raw <- numeric(n_days)
for (i in seq_len(n_days)) {
  week <- ceiling(i / 7)
  if (week %% 4 == 0) {
    # Recovery week — lower load, more rest days
    tss_raw[i] <- if (runif(1) < 0.45) 0 else runif(1, 15, 65)
  } else if (week > 22) {
    # Taper — volume near 60-70 % of the build load, a few more rest days
    tss_raw[i] <- if (runif(1) < 0.2) 0 else runif(1, 55, 100)
  } else {
    # Build / intensity block — progressive overload
    max_load    <- min(50 + week * 5, 155)
    tss_raw[i]  <- if (runif(1) < 0.18) 0 else runif(1, 40, max_load)
  }
}

# EWMA: CTL (42-day fitness) and ATL (7-day fatigue); TSB = previous-day CTL - ATL
ctl_k  <- 1 / 42
atl_k  <- 1 / 7
ctl    <- numeric(n_days)
atl    <- numeric(n_days)
tsb    <- numeric(n_days)
ctl[1] <- 30
atl[1] <- 30
tsb[1] <- 0
for (i in 2:n_days) {
  ctl[i] <- ctl[i - 1] + ctl_k * (tss_raw[i] - ctl[i - 1])
  atl[i] <- atl[i - 1] + atl_k * (tss_raw[i] - atl[i - 1])
  tsb[i] <- ctl[i - 1] - atl[i - 1]
}

df <- tibble::tibble(
  !!DATE := dates,
  !!TSS  := tss_raw,
  !!CTL  := ctl,
  !!ATL  := atl,
  !!TSB  := tsb
)

# Plot
# Form lives in its own strip below the load zero; its scale is derived from the data
tsb_lim    <- ceiling(max(abs(df[[TSB]]), na.rm = TRUE) / 10) * 10
tsb_factor <- STRIP_HALF / tsb_lim
tsb_y      <- STRIP_MID + df[[TSB]] * tsb_factor
y_top      <- max(df[[TSS]], df[[CTL]], df[[ATL]], na.rm = TRUE) * 1.05
y_bottom   <- STRIP_MID - STRIP_HALF * 1.2
# Pale tone of each ribbon over the page, so the legend swatch matches the drawn area
pale <- function(col) rgb(colorRamp(c(PAGE_BG, col))(RIBBON_ALPHA), maxColorValue = 255)
load_frac <- (0 - y_bottom) / (y_top - y_bottom)  # panel share below the load zero

p <- ggplot(df, aes(x = .data[[DATE]])) +
  # TSB ribbons, two-toned around the dashed zero line of the strip
  geom_ribbon(
    aes(ymin = pmin(tsb_y, STRIP_MID), ymax = STRIP_MID, color = "Fatigued (TSB < 0)"),
    fill = IMPRINT_PALETTE[5], alpha = RIBBON_ALPHA, linewidth = 0
  ) +
  geom_ribbon(
    aes(ymin = STRIP_MID, ymax = pmax(tsb_y, STRIP_MID), color = "Fresh (TSB > 0)"),
    fill = IMPRINT_PALETTE[3], alpha = RIBBON_ALPHA, linewidth = 0
  ) +
  # Daily TSS bars at their true values, behind the lines
  geom_segment(
    aes(xend = .data[[DATE]], y = 0, yend = .data[[TSS]], color = "Daily TSS"),
    linewidth = 0.45, alpha = 0.55
  ) +
  # ATL line - fatigue, faster-reacting to recent training
  geom_line(aes(y = .data[[ATL]], color = "Fatigue (ATL)"), linewidth = 1.0) +
  # CTL line - fitness, slowly built over ~42 days
  geom_line(aes(y = .data[[CTL]], color = "Fitness (CTL)"), linewidth = 1.3) +
  # TSB = 0 reference inside the strip
  geom_hline(yintercept = STRIP_MID, color = INK_SOFT, linewidth = 0.55, linetype = "dashed") +
  scale_color_manual(
    name   = "PMC Metrics",
    values = c("Fitness (CTL)" = IMPRINT_PALETTE[1], "Fatigue (ATL)" = IMPRINT_PALETTE[2],
               "Daily TSS" = INK_MUTED, "Fresh (TSB > 0)" = IMPRINT_PALETTE[3],
               "Fatigued (TSB < 0)" = IMPRINT_PALETTE[5]),
    breaks = c("Fitness (CTL)", "Fatigue (ATL)", "Daily TSS", "Fresh (TSB > 0)", "Fatigued (TSB < 0)"),
    guide = guide_legend(
      nrow = 1, title.position = "left",
      override.aes = list(
        fill      = c(NA, NA, NA, pale(IMPRINT_PALETTE[3]), pale(IMPRINT_PALETTE[5])),
        linewidth = c(1.3, 1.0, 1.0, 0, 0),
        alpha     = c(1, 1, 0.55, 1, 1)
      )
    )
  ) +
  scale_x_date(date_breaks = "1 month", date_labels = "%b %Y") +
  scale_y_continuous(
    name   = "Fitness / Fatigue / Daily TSS (points)",
    limits = c(y_bottom, y_top),
    breaks = seq(0, y_top, by = 30),
    expand = expansion(mult = 0),
    sec.axis = sec_axis(
      ~ (. - STRIP_MID) / tsb_factor,
      name   = "Form / TSB",
      breaks = tsb_lim * c(-1, -0.5, 0, 0.5, 1),
      labels = function(x) round(x)
    )
  ) +
  labs(title = "line-training-load-pmc · r · ggplot2 · anyplot.ai", x = NULL) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.y = element_line(color = GRID_COLOR, linewidth = 0.3),
    panel.grid.major.x = element_blank(),
    panel.grid.minor   = element_blank(),
    axis.title         = element_text(color = INK, size = 10),
    axis.title.y.left  = element_text(hjust = load_frac + (1 - load_frac) / 2),
    axis.title.y.right = element_text(color = INK_SOFT, size = 10, hjust = 1),
    axis.text          = element_text(color = INK_SOFT, size = 8),
    axis.text.x        = element_text(angle = 30, hjust = 1),
    axis.text.y.right  = element_text(color = INK_SOFT, size = 8),
    axis.line.x        = element_line(color = INK_SOFT, linewidth = 0.5),
    plot.title         = element_text(color = INK, size = 12, face = "bold"),
    legend.background  = element_rect(fill = ELEVATED_BG, color = INK_SOFT, linewidth = 0.3),
    legend.text        = element_text(color = INK_SOFT, size = 8),
    legend.title       = element_text(color = INK, size = 9),
    legend.position    = "top",
    legend.justification = "left",
    legend.direction   = "horizontal",
    legend.key.size    = unit(0.9, "lines"),
    axis.ticks         = element_blank(),
    plot.margin        = margin(15, 20, 10, 12)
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
