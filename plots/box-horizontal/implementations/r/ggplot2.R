#' anyplot.ai
#' box-horizontal: Horizontal Box Plot
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-09-02

library(ggplot2)
library(dplyr)
library(ragg)

# --- Theme tokens -------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)  # INK at 15 %, the style guide's grid tone
# Imprint palette
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")
BRAND <- IMPRINT_PALETTE[1]

# Columns: set these to your table's column names
JOB_TITLE <- "Job title"                    # role: categories
SALARY    <- "Annual Salary (thousands USD)"  # role: values

# Data: replace this block with your own table, for example df <- read.csv("salaries.csv", check.names = FALSE)
set.seed(42)
job_params <- tibble::tibble(
  job_title   = c("Data Scientist", "Software Engineer", "Product Manager",
                  "UX Designer", "Marketing Specialist", "Customer Support Rep",
                  "Sales Associate"),
  mean_salary = c(128, 122, 118, 96, 78, 58, 62),
  sd_salary   = c(18, 20, 16, 14, 12, 8, 15),
  n           = c(22, 30, 18, 20, 24, 26, 28)
)
df <- job_params %>%
  rowwise() %>%
  reframe(
    !!JOB_TITLE := job_title,
    !!SALARY    := pmax(rnorm(n, mean_salary, sd_salary), 30)
  )

# Plot: reads only df and the constants above
# Sort categories by median salary for easier comparison
ordered_titles <- df %>%
  group_by(.data[[JOB_TITLE]]) %>%
  summarise(median_salary = median(.data[[SALARY]])) %>%
  arrange(median_salary) %>%
  pull(.data[[JOB_TITLE]])
df[[JOB_TITLE]] <- factor(df[[JOB_TITLE]], levels = ordered_titles)

title_text <- "box-horizontal · r · ggplot2 · anyplot.ai"

p <- ggplot(df, aes(x = .data[[SALARY]], y = .data[[JOB_TITLE]])) +
  geom_boxplot(
    fill = BRAND, color = INK, alpha = 0.75,
    outlier.color = BRAND, outlier.alpha = 0.85, outlier.size = 2.6,
    linewidth = 0.5, width = 0.6
  ) +
  stat_summary(
    fun = mean, geom = "point", orientation = "y",
    shape = 23, size = 3.2, stroke = 1.1,
    fill = PAGE_BG, color = INK
  ) +
  labs(
    title = title_text,
    x = SALARY,
    y = NULL,
    caption = "◆ marks the mean; box marks the median and interquartile range"
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.y = element_blank(),
    panel.grid.minor.y = element_blank(),
    panel.grid.major.x = element_line(color = GRID, linewidth = 0.3),
    panel.grid.minor.x = element_blank(),
    axis.title.x      = element_text(color = INK, size = 10, margin = margin(t = 10)),
    axis.text.x       = element_text(color = INK_SOFT, size = 8),
    axis.text.y       = element_text(color = INK_SOFT, size = 9),
    axis.ticks        = element_blank(),
    plot.title        = element_text(color = INK, size = 12, margin = margin(b = 12)),
    plot.caption      = element_text(color = INK_SOFT, size = 7, margin = margin(t = 10)),
    plot.margin       = margin(t = 16, r = 24, b = 40, l = 12)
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
