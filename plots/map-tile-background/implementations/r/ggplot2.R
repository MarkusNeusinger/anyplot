#' anyplot.ai
#' map-tile-background: Map with Tile Background
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-31

library(ggplot2)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint marks ramp (colored points on the page), low -> high
SEQ_MARKS <- if (THEME == "light") {
  list(colours = c("#009E73", "#024582", "#351E45"), values = c(0, 0.687, 1))
} else {
  list(colours = c("#6F7E20", "#009E73", "#CDD9FF"), values = c(0, 0.21, 1))
}

# Constants
# NASA GIBS Blue Marble (public domain, keyless), Web Mercator tiles at zoom 3 (rows before columns).
# The tiles have no dark variant: they are drawn translucent over the page color in both themes.
TILE_URL   <- "https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/BlueMarble_ShadedRelief_Bathymetry/default/GoogleMapsCompatible_Level8/%d/%d/%d.jpeg"
TILE_ZOOM  <- 3L
TILE_ALPHA <- 0.7

# Columns: set these to your table's column names
CITY    <- "City"                                    # role: label
LON     <- "Longitude"                               # role: x
LAT     <- "Latitude"                                # role: y
VISITORS <- "International visitors (millions)"      # role: value

# Web Mercator helpers: vertical position in "degrees" so one unit is one degree of longitude
merc_y    <- function(lat) 180 / pi * log(tan(pi / 4 + lat * pi / 360))
tile_col  <- function(lon, z) floor((lon + 180) / 360 * 2^z)
tile_row  <- function(lat, z) floor((1 - log(tan(lat * pi / 180) + 1 / cos(lat * pi / 180)) / pi) / 2 * 2^z)

# Baseline JPEG decoder in base R: the R runtime has no jpeg/png package, and the tiles are JPEG.
# Returns the R, G and B channel matrices (0-255) of one sequential Huffman-coded image.
decode_jpeg <- function(b) {
  b <- as.integer(b)
  zz <- c(0, 1, 8, 16, 9, 2, 3, 10, 17, 24, 32, 25, 18, 11, 4, 5, 12, 19, 26, 33, 40, 48, 41, 34, 27,
          20, 13, 6, 7, 14, 21, 28, 35, 42, 49, 56, 57, 50, 43, 36, 29, 22, 15, 23, 30, 37, 44, 51,
          58, 59, 52, 45, 38, 31, 39, 46, 53, 60, 61, 54, 47, 55, 62, 63) + 1L
  qt <- list()
  ht <- list()
  pos <- 2L
  repeat {
    marker <- b[pos + 2L]
    end    <- pos + 2L + b[pos + 3L] * 256L + b[pos + 4L]
    p      <- pos + 5L
    if (marker == 0xC2L) stop("progressive JPEG is not supported")
    if (marker == 0xDBL) {
      while (p < end) {
        qt[[as.character(b[p] %% 16L)]] <- b[(p + 1L):(p + 64L)]
        p <- p + 65L
      }
    } else if (marker == 0xC4L) {
      while (p < end) {
        cnt <- b[(p + 1L):(p + 16L)]
        n   <- sum(cnt)
        first <- off <- integer(16)
        code <- 0L
        used <- 0L
        for (l in 1:16) {
          first[l] <- code
          off[l]   <- used
          code <- (code + cnt[l]) * 2L
          used <- used + cnt[l]
        }
        ht[[paste0(b[p] %/% 16L, b[p] %% 16L)]] <- list(cnt = cnt, first = first, off = off,
                                                          sym = b[(p + 17L):(p + 16L + n)])
        p <- p + 17L + n
      }
    } else if (marker == 0xC0L || marker == 0xC1L) {
      h  <- b[p + 1L] * 256L + b[p + 2L]
      w  <- b[p + 3L] * 256L + b[p + 4L]
      nf <- b[p + 5L]
      q  <- p + 6L + 3L * (seq_len(nf) - 1L)
      samp <- rbind(hs = b[q + 1L] %/% 16L, vs = b[q + 1L] %% 16L, tq = b[q + 2L])
    } else if (marker == 0xDDL && b[p] * 256L + b[p + 1L] > 0L) {
      stop("restart intervals are not supported")
    } else if (marker == 0xDAL) {
      tab <- b[p + 2L * seq_len(nf)]
      break
    }
    pos <- end
  }
  raw <- b[(end + 1L):length(b)]
  n   <- length(raw)
  raw <- raw[-(which(raw[-n] == 255L & raw[-1L] == 0L) + 1L)]
  bits <- bitwAnd(bitwShiftR(rep(raw, each = 8L), rep(7:0, times = length(raw))), 1L)
  bp <- 0L
  read_bits <- function(k) {
    if (k == 0L) return(0L)
    v <- sum(bits[bp + seq_len(k)] * 2^((k - 1L):0))
    bp <<- bp + k
    if (v < 2^(k - 1L)) v - 2^k + 1 else v
  }
  read_sym <- function(t) {
    code <- 0L
    for (l in 1:16) {
      code <- code * 2L + bits[bp + l]
      if (code - t$first[l] >= 0L && code - t$first[l] < t$cnt[l]) {
        bp <<- bp + l
        return(t$sym[t$off[l] + code - t$first[l] + 1L])
      }
    }
    stop("invalid Huffman code")
  }
  cosm <- outer(0:7, 0:7, function(u, x) cos((2 * x + 1) * u * pi / 16)) * 0.5
  cosm[1L, ] <- cosm[1L, ] / sqrt(2)
  hmax <- max(samp["hs", ])
  vmax <- max(samp["vs", ])
  mcux <- ceiling(w / (8L * hmax))
  mcuy <- ceiling(h / (8L * vmax))
  plane <- lapply(seq_len(nf), function(i) matrix(0, mcuy * samp["vs", i] * 8L, mcux * samp["hs", i] * 8L))
  pred <- numeric(nf)
  for (my in seq_len(mcuy)) for (mx in seq_len(mcux)) for (i in seq_len(nf)) {
    qz  <- qt[[as.character(samp["tq", i])]]
    dct <- ht[[paste0(0L, tab[i] %/% 16L)]]
    act <- ht[[paste0(1L, tab[i] %% 16L)]]
    for (v in seq_len(samp["vs", i])) for (u in seq_len(samp["hs", i])) {
      coef <- numeric(64)
      s <- read_sym(dct)
      pred[i] <- pred[i] + read_bits(s)
      coef[1L] <- pred[i] * qz[1L]
      k <- 2L
      while (k <= 64L) {
        rs <- read_sym(act)
        if (rs %% 16L == 0L) {
          if (rs == 0xF0L) { k <- k + 16L; next }
          break
        }
        k <- k + rs %/% 16L
        coef[zz[k]] <- read_bits(rs %% 16L) * qz[k]
        k <- k + 1L
      }
      block <- t(cosm) %*% matrix(coef, 8L, byrow = TRUE) %*% cosm + 128
      r0 <- ((my - 1L) * samp["vs", i] + v - 1L) * 8L
      c0 <- ((mx - 1L) * samp["hs", i] + u - 1L) * 8L
      plane[[i]][r0 + 1:8, c0 + 1:8] <- block
    }
  }
  up <- lapply(seq_len(nf), function(i) {
    plane[[i]][(seq_len(h) - 1L) %/% (vmax %/% samp["vs", i]) + 1L,
               (seq_len(w) - 1L) %/% (hmax %/% samp["hs", i]) + 1L]
  })
  cb <- up[[2L]] - 128
  cr <- up[[3L]] - 128
  lapply(list(up[[1L]] + 1.402 * cr, up[[1L]] - 0.344136 * cb - 0.714136 * cr, up[[1L]] + 1.772 * cb),
         function(ch) pmin(pmax(ch, 0), 255))
}

# Data: 12 major cities with annual international visitor counts (millions)
df <- tibble::tibble(
  !!CITY     := c("New York", "London", "Paris", "Tokyo", "Dubai",
                  "Singapore", "Sydney", "Mumbai", "Sao Paulo", "Toronto",
                  "Cairo", "Mexico City"),
  !!LON      := c(-74.01,  -0.13,   2.35, 139.69,  55.27,
                  103.82, 151.21,  72.88, -46.63, -79.38,
                   31.24, -99.13),
  !!LAT      := c( 40.71,  51.51,  48.85,  35.69,  25.20,
                    1.35, -33.87,  19.08, -23.55,  43.65,
                   30.04,  19.43),
  !!VISITORS := c(13.6, 19.1, 19.0, 14.2, 21.3,
                  19.8,  4.7, 10.5,  3.0,  3.1,
                   3.7,  4.4)
)

# Plot: view fitted to the data bounds (Web Mercator), tiles fetched for exactly that view
view_x <- c(min(df[[LON]]) - 14, max(df[[LON]]) + 14)
view_y <- merc_y(c(min(df[[LAT]]) - 14, max(df[[LAT]]) + 15))
df$y   <- merc_y(df[[LAT]])

n_tiles <- 2^TILE_ZOOM
cols    <- tile_col(view_x[1], TILE_ZOOM):tile_col(view_x[2], TILE_ZOOM)
rows    <- tile_row(max(df[[LAT]]) + 15, TILE_ZOOM):tile_row(min(df[[LAT]]) - 14, TILE_ZOOM)

red <- green <- blue <- matrix(0, 256 * length(rows), 256 * length(cols))
for (i in seq_along(rows)) {
  for (j in seq_along(cols)) {
    file <- file.path(tempdir(), sprintf("tile-%d-%d-%d.jpeg", TILE_ZOOM, rows[i], cols[j]))
    if (!file.exists(file)) {
      utils::download.file(sprintf(TILE_URL, TILE_ZOOM, rows[i], cols[j]), file, mode = "wb", quiet = TRUE)
    }
    rgb_tile <- decode_jpeg(readBin(file, "raw", file.size(file)))
    r_idx <- (i - 1) * 256 + 1:256
    c_idx <- (j - 1) * 256 + 1:256
    red[r_idx, c_idx]   <- rgb_tile[[1]]
    green[r_idx, c_idx] <- rgb_tile[[2]]
    blue[r_idx, c_idx]  <- rgb_tile[[3]]
  }
}
page    <- as.vector(grDevices::col2rgb(PAGE_BG))
mosaic  <- matrix(
  grDevices::rgb(TILE_ALPHA * red   + (1 - TILE_ALPHA) * page[1],
                 TILE_ALPHA * green + (1 - TILE_ALPHA) * page[2],
                 TILE_ALPHA * blue  + (1 - TILE_ALPHA) * page[3], maxColorValue = 255),
  nrow = nrow(red)
)
tile_extent <- list(
  xmin = min(cols) / n_tiles * 360 - 180, xmax = (max(cols) + 1) / n_tiles * 360 - 180,
  ymax = 180 * (1 - 2 * min(rows) / n_tiles), ymin = 180 * (1 - 2 * (max(rows) + 1) / n_tiles)
)

# Label the six most visited cities; labels sit beside their marker,
# west of the prime meridian to its left, elsewhere to its right
top_n        <- min(6, nrow(df))
label_cities <- df[order(-df[[VISITORS]])[seq_len(top_n)], ]
label_cities$side <- ifelse(label_cities[[LON]] < 0, -1, 1)

leader <- label_cities[[CITY]][1]
title_str  <- "Global City Tourism · map-tile-background · r · ggplot2 · anyplot.ai"
title_size <- max(8, round(12 * 67 / nchar(title_str)))

lat_ticks <- seq(-40, 60, by = 20)

p <- ggplot() +
  annotation_raster(
    mosaic,
    xmin = tile_extent$xmin, xmax = tile_extent$xmax,
    ymin = tile_extent$ymin, ymax = tile_extent$ymax,
    interpolate = TRUE
  ) +
  geom_point(
    data   = df,
    aes(x = .data[[LON]], y = y, fill = .data[[VISITORS]], size = .data[[VISITORS]]),
    color  = PAGE_BG,
    shape  = 21,
    stroke = 0.6
  ) +
  geom_label(
    data          = label_cities,
    aes(x = .data[[LON]] + side * 7, y = y + ifelse(side < 0, -5, 4),
        label = .data[[CITY]], hjust = ifelse(side < 0, 1, 0)),
    fill          = ELEVATED_BG,
    colour        = INK,
    border.colour = NA,
    linewidth     = 0,
    label.padding = unit(0.15, "lines"),
    size          = 2.6,
    fontface      = "bold"
  ) +
  scale_fill_gradientn(
    colours = SEQ_MARKS$colours,
    values  = SEQ_MARKS$values,
    name    = "Annual visitors\n(millions)"
  ) +
  scale_size_continuous(
    range = c(3, 10),
    guide = "none"
  ) +
  scale_y_continuous(breaks = merc_y(lat_ticks), labels = lat_ticks) +
  coord_fixed(xlim = view_x, ylim = view_y, expand = FALSE) +
  labs(
    title    = title_str,
    subtitle = sprintf("Top %d destinations labelled · %s leads at %.1fM international visitors/yr",
                       top_n, leader, label_cities[[VISITORS]][1]),
    caption  = "Imagery: NASA GIBS",
    x        = "Longitude (°)",
    y        = "Latitude (°)"
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG,     color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG,     color = NA),
    panel.grid        = element_blank(),
    panel.border      = element_rect(fill = NA,          color = INK_SOFT, linewidth = 0.3),
    axis.ticks        = element_line(color = INK_SOFT,   linewidth = 0.3),
    axis.title        = element_text(color = INK_SOFT,   size = 10),
    axis.text         = element_text(color = INK_SOFT,   size = 8),
    plot.title        = element_text(color = INK,        size = title_size, face = "bold"),
    plot.subtitle     = element_text(color = INK_SOFT,   size = 8),
    plot.caption      = element_text(color = INK_SOFT,   size = 7),
    legend.background = element_rect(fill = ELEVATED_BG, color = INK_SOFT, linewidth = 0.3),
    legend.text       = element_text(color = INK_SOFT,   size = 8),
    legend.title      = element_text(color = INK,        size = 9),
    legend.key        = element_rect(fill = NA,           color = NA),
    plot.margin       = unit(c(0.4, 0.4, 0.4, 0.4), "cm")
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
