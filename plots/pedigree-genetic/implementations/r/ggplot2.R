#' anyplot.ai
#' pedigree-genetic: Pedigree Chart for Genetic Inheritance
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 87/100 | Created: 2026-12-23

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants: pedigree notation and layout, in units of the gap between two people
SEX_SHAPES  <- c(male = 22, female = 21, unknown = 23)
SEX_LABELS  <- c(male = "Male", female = "Female", unknown = "Unknown sex")
ROW_GAP     <- 1.6   # vertical distance between two generations
SIB_DROP    <- 0.8   # depth of the sibship line below the parents' mating line
SYMBOL_HALF <- 0.24  # half the symbol height, where the child drops end
SLASH_HALF  <- 0.34  # half the extent of the deceased slash

# Columns: set these to your table's column names
PERSON   <- "Person"                    # role: person_id
FATHER   <- "Father"                    # role: father_id
MOTHER   <- "Mother"                    # role: mother_id
SEX      <- "Sex"                       # role: sex
AFFECTED <- "Colour vision deficiency"  # role: affected
DECEASED <- "Deceased"                  # role: deceased
PROBAND  <- "Proband"                   # role: proband

# Data: replace this block with your own table, for example df <- read.csv("family.csv", check.names = FALSE)
df <- tibble::tibble(
  !!PERSON := c("I-1", "I-2",
                "II-1", "II-2", "II-3", "II-4",
                "III-1", "III-2", "III-3", "III-4", "III-5", "III-6", "III-7", "III-8",
                "IV-1", "IV-2", "IV-3", "IV-4", "IV-5"),
  !!FATHER := c(NA, NA,
                NA, "I-1", "I-1", NA,
                NA, "II-1", "II-1", "II-1", NA, "II-3", "II-3", "II-3",
                "III-1", "III-1", "III-1", "III-4", "III-4"),
  !!MOTHER := c(NA, NA,
                NA, "I-2", "I-2", NA,
                NA, "II-2", "II-2", "II-2", NA, "II-4", "II-4", "II-4",
                "III-2", "III-2", "III-2", "III-5", "III-5"),
  !!SEX := c("male", "female",
             "male", "female", "male", "female",
             "male", "female", "male", "male", "female", "female", "male", "unknown",
             "male", "female", "male", "female", "male"),
  !!AFFECTED := c(TRUE, FALSE,
                  FALSE, FALSE, FALSE, FALSE,
                  FALSE, FALSE, TRUE, FALSE, FALSE, FALSE, FALSE, FALSE,
                  TRUE, FALSE, FALSE, FALSE, FALSE),
  !!DECEASED := c(TRUE, TRUE,
                  TRUE, FALSE, FALSE, FALSE,
                  rep(FALSE, 8),
                  rep(FALSE, 5)),
  !!PROBAND := c(rep(FALSE, 14),
                 TRUE, FALSE, FALSE, FALSE, FALSE)
)

# Plot: reads only df and the constants above
ped <- df |>
  transmute(
    id         = as.character(.data[[PERSON]]),
    father     = na_if(as.character(.data[[FATHER]]), ""),
    mother     = na_if(as.character(.data[[MOTHER]]), ""),
    sex        = as.character(.data[[SEX]]),
    affected   = as.logical(.data[[AFFECTED]]),
    deceased   = as.logical(.data[[DECEASED]]) %in% TRUE,
    proband    = as.logical(.data[[PROBAND]]) %in% TRUE
  ) |>
  mutate(
    father = if_else(father %in% id & mother %in% id, father, NA_character_),
    mother = if_else(is.na(father), NA_character_, mother)
  )

# Couples follow from shared children; each person's partner is the other parent
couples <- ped |> filter(!is.na(father)) |> distinct(father, mother)
ped$partner <- coalesce(couples$mother[match(ped$id, couples$father)],
                        couples$father[match(ped$id, couples$mother)])

# Generations from the descent: a child sits one row below its parents, a partner
# from outside the family in the row of the spouse, the founders in row I
generation <- rep(1L, nrow(ped))
for (pass in seq_len(nrow(ped))) {
  below_parents <- pmax(generation[match(ped$father, ped$id)], generation[match(ped$mother, ped$id)]) + 1L
  generation <- coalesce(below_parents, below_parents[match(ped$partner, ped$id)], 1L)
}
ped <- ped |>
  mutate(generation = generation, y = -generation * ROW_GAP, x = NA_real_) |>
  arrange(generation) |>
  mutate(number = row_number(), .by = generation)

# Layout, row by row: siblings centred under their parents, partners beside them
for (g in sort(unique(ped$generation))) {
  rows <- which(ped$generation == g)
  sibship <- paste(ped$father[rows], ped$mother[rows])
  mid <- (ped$x[match(ped$father[rows], ped$id)] + ped$x[match(ped$mother[rows], ped$id)]) / 2
  rank <- ave(seq_along(rows), sibship, FUN = seq_along)
  size <- ave(seq_along(rows), sibship, FUN = length)
  wanted <- mid + rank - (size + 1) / 2
  partner_pos <- match(ped$partner[rows], ped$id[rows])
  wanted <- coalesce(wanted, wanted[partner_pos] + sign(seq_along(rows) - partner_pos))
  wanted[is.na(wanted)] <- -Inf
  start <- min(c(wanted[is.finite(wanted)], 1)) - 1
  ped$x[rows] <- Reduce(\(prev, w) max(w, prev + 1), wanted, accumulate = TRUE, init = start)[-1]

  # A sibship pushed to the right pulls its parents (and their row to the right) over it
  pushed <- ped[rows, ] |>
    filter(!is.na(father)) |>
    group_by(father, mother) |>
    summarise(centre = mean(x), .groups = "drop")
  for (k in seq_len(nrow(pushed))) {
    parents <- match(c(pushed$father[k], pushed$mother[k]), ped$id)
    shift <- pushed$centre[k] - mean(ped$x[parents])
    if (shift > 0) {
      moved <- which(ped$generation == ped$generation[parents[1]] & ped$x >= min(ped$x[parents]))
      ped$x[moved] <- ped$x[moved] + shift
    }
  }
}

# Lines of descent: mating line, drop to the sibship line, sibship line, drop to each child
couple_xy <- couples |>
  mutate(
    x1 = ped$x[match(father, ped$id)], x2 = ped$x[match(mother, ped$id)],
    y  = ped$y[match(father, ped$id)], mid = (x1 + x2) / 2, ysib = y - SIB_DROP
  )
children <- ped |>
  filter(!is.na(father)) |>
  left_join(couple_xy |> select(father, mother, mid, ysib), by = c("father", "mother"))
sibship_lines <- children |>
  group_by(father, mother, mid, ysib) |>
  summarise(xmin = min(x, mid), xmax = max(x, mid), .groups = "drop")
line_segments <- bind_rows(
  couple_xy |> transmute(x = x1, xend = x2, y = y, yend = y),
  couple_xy |> transmute(x = mid, xend = mid, y = y, yend = ysib),
  sibship_lines |> transmute(x = xmin, xend = xmax, y = ysib, yend = ysib),
  children |> transmute(x = x, xend = x, yend = y + SYMBOL_HALF, y = ysib)
)

rows_label <- ped |>
  distinct(generation, y) |>
  mutate(label = as.character(utils::as.roman(generation)), x = min(ped$x) - 1.1)
status_levels <- c("Affected", "Unaffected")
ped <- ped |>
  mutate(
    status = factor(if_else(affected, status_levels[1], status_levels[2]), levels = status_levels),
    sex    = factor(sex, levels = names(SEX_SHAPES))
  )
deceased <- ped |> filter(deceased)
proband  <- ped |> filter(proband)

title <- "Red-Green Colour Vision Deficiency · pedigree-genetic · r · ggplot2 · anyplot.ai"
title_size <- max(8, round(12 * min(1, 67 / nchar(title))))

p <- ggplot() +
  geom_segment(data = line_segments, aes(x = x, xend = xend, y = y, yend = yend),
               colour = INK_SOFT, linewidth = 0.55, lineend = "square") +
  geom_point(data = ped, aes(x = x, y = y, shape = sex, fill = status),
             size = 7.5, stroke = 0.9, colour = INK) +
  geom_segment(data = deceased,
               aes(x = x - SLASH_HALF, xend = x + SLASH_HALF,
                   y = y - SLASH_HALF, yend = y + SLASH_HALF, linetype = DECEASED),
               colour = INK, linewidth = 0.7, key_glyph = "abline") +
  geom_segment(data = proband,
               aes(x = x - 0.78, xend = x - 0.3, y = y - 0.5, yend = y - 0.2, colour = PROBAND),
               linewidth = 0.8, arrow = arrow(length = unit(2.2, "mm"), type = "closed")) +
  geom_text(data = ped, aes(x = x, y = y - 0.5, label = number),
            colour = INK_SOFT, size = 3) +
  geom_text(data = rows_label, aes(x = x, y = y, label = label),
            colour = INK, size = 4.2, fontface = "bold", hjust = 0.5) +
  scale_shape_manual(values = SEX_SHAPES, labels = SEX_LABELS, name = SEX, drop = TRUE) +
  scale_fill_manual(values = setNames(c(IMPRINT_PALETTE[1], PAGE_BG), status_levels),
                    name = AFFECTED, na.value = INK_SOFT) +
  scale_linetype_manual(values = setNames("solid", DECEASED), name = NULL) +
  scale_colour_manual(values = setNames(INK, PROBAND), name = NULL) +
  guides(
    shape    = guide_legend(order = 1, override.aes = list(fill = PAGE_BG, size = 5)),
    fill     = guide_legend(order = 2, override.aes = list(shape = 21, size = 5)),
    linetype = guide_legend(order = 3),
    colour   = guide_legend(order = 4)
  ) +
  coord_fixed(clip = "off") +
  scale_x_continuous(expand = expansion(add = 0.4)) +
  scale_y_continuous(expand = expansion(add = c(0.7, 0.45))) +
  labs(title = title, subtitle = "An invented family with an X-linked recessive trait") +
  theme_void(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, colour = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, colour = NA),
    plot.title        = element_text(colour = INK, size = title_size, face = "bold",
                                     margin = margin(b = 4)),
    plot.subtitle     = element_text(colour = INK_SOFT, size = 9, margin = margin(b = 8)),
    plot.margin       = margin(14, 18, 14, 18),
    legend.position   = "right",
    legend.background = element_rect(fill = ELEVATED_BG, colour = NA),
    legend.margin     = margin(8, 10, 8, 10),
    legend.spacing.y  = unit(4, "pt"),
    legend.text       = element_text(colour = INK_SOFT, size = 8),
    legend.title      = element_text(colour = INK, size = 10),
    legend.key        = element_rect(fill = ELEVATED_BG, colour = NA),
    legend.key.size   = unit(16, "pt")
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
