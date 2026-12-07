#' anyplot.ai
#' datamatrix-basic: Basic Data Matrix 2D Barcode
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-05-20

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens
THEME    <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG  <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK      <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Barcode module colors (data colors, constant across themes)
CELL_DARK  <- "#1A1A17"
CELL_LIGHT <- "#FAF8F1"

# Constants: Data Matrix ECC 200, 16x16 symbol = 14x14 data region, 12 data + 12 check codewords
SIZE     <- 16L
QZ       <- 2L   # quiet zone width in modules
N_DATA   <- 12L
N_CHECK  <- 12L

# Data: the content to encode; replace it with your own text (up to 12 codewords for a 16x16 symbol)
CONTENT <- "SN-2024-08751"

# ASCII encoding: digit pairs share one codeword, other characters take code + 1
chars <- utf8ToInt(CONTENT)
is_digit <- chars >= 48L & chars <= 57L
words <- integer(0)
i <- 1L
while (i <= length(chars)) {
  if (i < length(chars) && is_digit[i] && is_digit[i + 1L]) {
    words <- c(words, 130L + (chars[i] - 48L) * 10L + (chars[i + 1L] - 48L))
    i <- i + 2L
  } else {
    words <- c(words, chars[i] + 1L)
    i <- i + 1L
  }
}
stopifnot(length(words) <= N_DATA)

# Pad to capacity: first pad is 129, the others are scrambled by position
n_content <- length(words)
while (length(words) < N_DATA) {
  pos <- length(words) + 1L
  pad <- if (pos == n_content + 1L) 129L else 129L + (149L * pos) %% 253L + 1L
  words <- c(words, if (pad > 254L) pad - 254L else pad)
}

# Reed-Solomon check codewords over GF(256), primitive polynomial 0x12D
gf_exp <- integer(510)
gf_log <- integer(256)
v <- 1L
for (k in 0:254) {
  gf_exp[k + 1L] <- v
  gf_log[v + 1L] <- k
  v <- bitwShiftL(v, 1L)
  if (v >= 256L) v <- bitwXor(v, 301L)
}
gf_exp[256:510] <- gf_exp[1:255]
gf_mul <- function(a, b) if (a == 0L || b == 0L) 0L else gf_exp[gf_log[a + 1L] + gf_log[b + 1L] + 1L]

gen <- 1L
for (k in seq_len(N_CHECK)) {
  nxt <- c(gen, 0L)
  nxt[-1] <- bitwXor(nxt[-1], vapply(gen, gf_mul, integer(1), b = gf_exp[k + 1L]))
  gen <- nxt
}
check <- integer(N_CHECK)
for (w in words) {
  fb <- bitwXor(w, check[1])
  check <- c(check[-1], 0L)
  if (fb != 0L) check <- bitwXor(check, vapply(gen[-1], gf_mul, integer(1), b = fb))
}
codewords <- c(words, check)

# Module placement (ISO/IEC 16022 Annex F) in the 14x14 data region
NR <- SIZE - 2L
placed <- matrix(0L, NR, NR)
bits   <- matrix(0L, NR, NR)
put <- function(r, c, cw, bit) {
  if (r < 0L) { r <- r + NR; c <- c + 4L - ((NR + 4L) %% 8L) }
  if (c < 0L) { c <- c + NR; r <- r + 4L - ((NR + 4L) %% 8L) }
  placed[r + 1L, c + 1L] <<- 1L
  bits[r + 1L, c + 1L]   <<- bitwAnd(bitwShiftR(codewords[cw], 8L - bit), 1L)
}
utah <- function(r, c, cw) {
  put(r - 2L, c - 2L, cw, 1L); put(r - 2L, c - 1L, cw, 2L)
  put(r - 1L, c - 2L, cw, 3L); put(r - 1L, c - 1L, cw, 4L); put(r - 1L, c, cw, 5L)
  put(r, c - 2L, cw, 6L); put(r, c - 1L, cw, 7L); put(r, c, cw, 8L)
}
corner <- function(cells, cw) {
  for (k in seq_len(8L)) put(cells[[k]][1], cells[[k]][2], cw, k)
}
cw <- 1L
r <- 4L
c <- 0L
repeat {
  if (r == NR && c == 0L) {
    corner(list(c(NR - 1L, 0L), c(NR - 1L, 1L), c(NR - 1L, 2L), c(0L, NR - 2L),
                c(0L, NR - 1L), c(1L, NR - 1L), c(2L, NR - 1L), c(3L, NR - 1L)), cw)
    cw <- cw + 1L
  }
  if (r == NR - 2L && c == 0L && NR %% 4L != 0L) {
    corner(list(c(NR - 3L, 0L), c(NR - 2L, 0L), c(NR - 1L, 0L), c(0L, NR - 4L),
                c(0L, NR - 3L), c(0L, NR - 2L), c(0L, NR - 1L), c(1L, NR - 1L)), cw)
    cw <- cw + 1L
  }
  repeat {
    if (r < NR && c >= 0L && placed[r + 1L, c + 1L] == 0L) { utah(r, c, cw); cw <- cw + 1L }
    r <- r - 2L; c <- c + 2L
    if (!(r >= 0L && c < NR)) break
  }
  r <- r + 1L; c <- c + 3L
  repeat {
    if (r >= 0L && c < NR && placed[r + 1L, c + 1L] == 0L) { utah(r, c, cw); cw <- cw + 1L }
    r <- r + 2L; c <- c - 2L
    if (!(r < NR && c >= 0L)) break
  }
  r <- r + 3L; c <- c + 1L
  if (r >= NR && c >= NR) break
}
stopifnot(cw == N_DATA + N_CHECK + 1L)
# Fixed pattern for the modules the codewords leave over (lower right corner)
bits[NR, NR] <- 1L
bits[NR - 1L, NR - 1L] <- 1L

# Assemble the symbol: finder L on the left and bottom, clock pattern on the top and right
mat <- matrix(0L, SIZE, SIZE)
mat[2:(SIZE - 1L), 2:(SIZE - 1L)] <- bits
mat[, 1L]    <- 1L
mat[SIZE, ]  <- 1L
mat[1L, ]    <- as.integer(seq_len(SIZE) %% 2L == 1L)
mat[, SIZE]  <- as.integer(seq_len(SIZE) %% 2L == SIZE %% 2L)

# Embed the symbol in its quiet zone
total      <- SIZE + 2L * QZ
padded_mat <- matrix(0L, total, total)
padded_mat[(QZ + 1L):(QZ + SIZE), (QZ + 1L):(QZ + SIZE)] <- mat

# One row per module (row 1 of the matrix is the top row of the symbol)
tiles <- expand.grid(col = seq_len(total), row = seq_len(total)) %>%
  mutate(module = padded_mat[cbind(row, col)], y = total + 1L - row)

# Plot
p <- ggplot(tiles, aes(x = col, y = y, fill = factor(module))) +
  geom_tile(color = NA) +
  scale_fill_manual(
    values = c("0" = CELL_LIGHT, "1" = CELL_DARK),
    guide  = "none"
  ) +
  coord_fixed(ratio = 1) +
  labs(
    title    = "datamatrix-basic · r · ggplot2 · anyplot.ai",
    subtitle = sprintf('Medical device serial "%s"  |  %dx%d  |  ECC 200', CONTENT, SIZE, SIZE)
  ) +
  theme_void() +
  theme(
    plot.background = element_rect(fill = PAGE_BG, color = PAGE_BG),
    plot.title      = element_text(
      color  = INK,      size   = 12, face = "bold",
      hjust  = 0.5,      margin = margin(b = 4)
    ),
    plot.subtitle   = element_text(
      color  = INK_SOFT, size   = 9,
      hjust  = 0.5,      margin = margin(b = 8)
    ),
    plot.margin     = margin(24, 24, 24, 24)
  )

# Save (square canvas: 6 in x 6 in x 400 dpi = 2400x2400 px)
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)
