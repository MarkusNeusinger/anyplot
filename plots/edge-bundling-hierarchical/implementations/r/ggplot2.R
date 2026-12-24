#' anyplot.ai
#' edge-bundling-hierarchical: Hierarchical Edge Bundling Diagram
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 85/100 | Created: 2026-12-24

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
BUNDLING   <- 0.85  # 0 = straight lines, 1 = curves follow the hierarchy fully
GROUP_R    <- 0.45  # radius of the group control points (leaves sit on radius 1)
GAP_SLOTS  <- 1.6   # empty leaf slots between two neighbouring groups
CURVE_PTS  <- 60    # points evaluated along each B-spline
LABEL_R    <- 1.06  # radius where the leaf names start
CHAR_W     <- 0.037 # width of one leaf-name character in units of the circle radius

# Clamped B-spline through the straightened control points (Holten's beta)
bundle_curve <- function(cx, cy, beta, n) {
  k <- length(cx)
  s <- seq(0, 1, length.out = k)
  bx <- beta * cx + (1 - beta) * (cx[1] + s * (cx[k] - cx[1]))
  by <- beta * cy + (1 - beta) * (cy[1] + s * (cy[k] - cy[1]))
  basis <- splines::bs(seq(0, 1, length.out = n), df = k, degree = min(3, k - 1),
                       intercept = TRUE, Boundary.knots = c(0, 1))
  list(x = as.vector(basis %*% bx), y = as.vector(basis %*% by))
}

# Columns: set these to your table's column names
CONDITION       <- "Index diagnosis"           # role: source
CONDITION_GROUP <- "Index chapter"             # role: source_group
COMORBIDITY     <- "Co-occurring diagnosis"    # role: target
COMORBID_GROUP  <- "Co-occurring chapter"      # role: target_group
STRENGTH        <- "Comorbidity strength"      # role: weight

# Data: replace this block with your own table, for example df <- read.csv("comorbidity.csv", check.names = FALSE)
set.seed(42)
chapters <- list(
  "Circulatory"          = c("Hypertension", "Coronary disease", "Heart failure",
                             "Atrial fibrillation", "Stroke", "Arterial disease",
                             "Venous thrombosis"),
  "Endocrine & metabolic" = c("Type 2 diabetes", "Obesity", "Dyslipidemia", "Hypothyroidism",
                              "Gout", "Low vitamin D"),
  "Respiratory"          = c("COPD", "Asthma", "Sleep apnea", "Pneumonia", "Lung fibrosis"),
  "Mental & behavioural" = c("Depression", "Anxiety disorder", "Alcohol misuse",
                             "Bipolar disorder", "Dementia", "PTSD"),
  "Nervous system"       = c("Migraine", "Epilepsy", "Parkinson's", "Neuropathy",
                             "Multiple sclerosis", "Insomnia"),
  "Musculoskeletal"      = c("Osteoarthritis", "Rheumatoid arthritis", "Osteoporosis",
                             "Low back pain", "Fibromyalgia"),
  "Digestive"            = c("GERD", "Fatty liver", "Liver cirrhosis",
                             "Irritable bowel", "Crohn's disease", "Gallstones")
)
affinity <- matrix(0.03, 7, 7, dimnames = list(names(chapters), names(chapters)))
strong <- rbind(
  c("Circulatory", "Circulatory", 0.30), c("Circulatory", "Endocrine & metabolic", 0.55),
  c("Endocrine & metabolic", "Endocrine & metabolic", 0.30), c("Circulatory", "Respiratory", 0.28),
  c("Mental & behavioural", "Mental & behavioural", 0.30), c("Mental & behavioural", "Nervous system", 0.45),
  c("Endocrine & metabolic", "Digestive", 0.35), c("Digestive", "Digestive", 0.25),
  c("Musculoskeletal", "Mental & behavioural", 0.28), c("Musculoskeletal", "Endocrine & metabolic", 0.22),
  c("Respiratory", "Respiratory", 0.25), c("Respiratory", "Endocrine & metabolic", 0.18),
  c("Musculoskeletal", "Musculoskeletal", 0.25), c("Nervous system", "Nervous system", 0.20),
  c("Circulatory", "Nervous system", 0.15)
)
affinity[strong[, 1:2]] <- as.numeric(strong[, 3])
affinity[strong[, 2:1]] <- as.numeric(strong[, 3])
diagnoses <- tibble::tibble(name = unlist(chapters), chapter = rep(names(chapters), lengths(chapters)))
pairs <- t(combn(nrow(diagnoses), 2))
p_link <- affinity[cbind(diagnoses$chapter[pairs[, 1]], diagnoses$chapter[pairs[, 2]])]
is_kept <- runif(nrow(pairs)) < p_link
kept <- pairs[is_kept, ]
flip <- runif(nrow(kept)) < 0.5
from <- ifelse(flip, kept[, 2], kept[, 1])
to   <- ifelse(flip, kept[, 1], kept[, 2])
df <- tibble::tibble(
  !!CONDITION       := diagnoses$name[from],
  !!CONDITION_GROUP := diagnoses$chapter[from],
  !!COMORBIDITY     := diagnoses$name[to],
  !!COMORBID_GROUP  := diagnoses$chapter[to],
  !!STRENGTH        := pmin(8, 1 + rpois(nrow(kept), 1 + 10 * p_link[is_kept]))
)

# Plot: reads only df and the constants above
df <- df |> filter(if_all(all_of(c(CONDITION, CONDITION_GROUP, COMORBIDITY, COMORBID_GROUP)), \(v) !is.na(v)))  # a link needs both ends
leaves <- bind_rows(
  tibble::tibble(leaf = df[[CONDITION]], group = df[[CONDITION_GROUP]]),
  tibble::tibble(leaf = df[[COMORBIDITY]], group = df[[COMORBID_GROUP]])
) |>
  distinct(leaf, .keep_all = TRUE) |>
  mutate(group = factor(group, levels = unique(c(df[[CONDITION_GROUP]], df[[COMORBID_GROUP]])))) |>
  arrange(group) |>
  mutate(slot = row_number() - 1 + (as.integer(group) - 1) * GAP_SLOTS)
total_slots <- max(leaves$slot) + 1 + GAP_SLOTS
leaves <- leaves |>
  mutate(theta = pi / 2 - 2 * pi * slot / total_slots, x = cos(theta), y = sin(theta))
groups <- leaves |>
  group_by(group) |>
  summarise(lo = min(theta), hi = max(theta), theta = mean(theta), .groups = "drop") |>
  mutate(gx = GROUP_R * cos(theta), gy = GROUP_R * sin(theta))
group_colors <- setNames(IMPRINT_PALETTE[seq_along(levels(leaves$group))], levels(leaves$group))

src <- leaves[match(df[[CONDITION]], leaves$leaf), ]
tgt <- leaves[match(df[[COMORBIDITY]], leaves$leaf), ]
src_g <- groups[match(src$group, groups$group), ]
tgt_g <- groups[match(tgt$group, groups$group), ]
links <- bind_rows(lapply(seq_len(nrow(df)), function(i) {
  same <- src$group[i] == tgt$group[i]
  ctrl_x <- if (same) c(src$x[i], src_g$gx[i], tgt$x[i]) else c(src$x[i], src_g$gx[i], 0, tgt_g$gx[i], tgt$x[i])
  ctrl_y <- if (same) c(src$y[i], src_g$gy[i], tgt$y[i]) else c(src$y[i], src_g$gy[i], 0, tgt_g$gy[i], tgt$y[i])
  curve <- bundle_curve(ctrl_x, ctrl_y, BUNDLING, CURVE_PTS)
  tibble::tibble(link = i, group = src$group[i], weight = df[[STRENGTH]][i], x = curve$x, y = curve$y)
}))

arc_pad <- 0.35 * 2 * pi / total_slots
arcs <- bind_rows(lapply(seq_len(nrow(groups)), function(i) {
  theta <- seq(groups$lo[i] - arc_pad, groups$hi[i] + arc_pad, length.out = 40)
  tibble::tibble(group = groups$group[i], x = 1.025 * cos(theta), y = 1.025 * sin(theta))
}))

labels <- leaves |>
  mutate(
    deg = theta * 180 / pi,
    left = cos(theta) < 0,
    angle = ifelse(left, deg + 180, deg),
    hjust = ifelse(left, 1, 0),
    lx = LABEL_R * cos(theta), ly = LABEL_R * sin(theta)
  )
extent <- LABEL_R + CHAR_W * max(nchar(labels$leaf))  # room for the longest leaf name

title <- "Comorbidity Between Diagnoses · edge-bundling-hierarchical · r · ggplot2 · anyplot.ai"
title_size <- max(8, round(12 * min(1, 67 / nchar(title))))

p <- ggplot() +
  geom_path(data = links, aes(x = x, y = y, group = link, colour = group, linewidth = weight),
            alpha = 0.38, lineend = "round") +
  geom_path(data = arcs, aes(x = x, y = y, group = group, colour = group),
            linewidth = 2.2, lineend = "round", show.legend = FALSE) +
  geom_point(data = leaves, aes(x = x, y = y, colour = group), size = 1.1, show.legend = FALSE) +
  geom_text(data = labels, aes(x = lx, y = ly, label = leaf, angle = angle, hjust = hjust),
            colour = INK_SOFT, size = 2.5, vjust = 0.5) +
  scale_colour_manual(values = group_colors, name = "Diagnosis chapter · links coloured by the index diagnosis",
                      guide = guide_legend(order = 1, nrow = 2, override.aes = list(linewidth = 2.2, alpha = 1))) +
  continuous_scale("linewidth", palette = scales::rescale_pal(c(0.25, 1.6)), name = STRENGTH,
                   na.value = 0.25,  # a link without a weight is drawn at the thinnest width
                   guide = guide_legend(order = 2, override.aes = list(colour = INK_SOFT, alpha = 1))) +
  coord_equal(xlim = c(-extent, extent), ylim = c(-extent, extent), expand = FALSE, clip = "off") +
  labs(title = title) +
  theme_void(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, colour = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, colour = NA),
    plot.title        = element_text(colour = INK, size = title_size, hjust = 0.5,
                                     margin = margin(b = 6)),
    legend.position   = "bottom",
    legend.box        = "vertical",
    legend.background = element_rect(fill = ELEVATED_BG, colour = NA),
    legend.margin     = margin(4, 8, 4, 8),
    legend.text       = element_text(colour = INK_SOFT, size = 8),
    legend.title      = element_text(colour = INK, size = 9),
    legend.title.position = "top",
    legend.key        = element_rect(fill = NA, colour = NA),
    legend.key.width  = unit(16, "pt"),
    plot.margin       = margin(14, 14, 10, 14)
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
