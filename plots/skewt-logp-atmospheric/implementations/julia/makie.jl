# anyplot.ai
# skewt-logp-atmospheric: Skew-T Log-P Atmospheric Diagram
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames

# Theme tokens
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette, canonical order
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants
const SKEW      = 45.0     # x shift in °C per decade of pressure: the skew of the isotherms
const LV_CONST  = 2.501e6  # latent heat of vaporisation, J/kg
const RD_CONST  = 287.0    # gas constant of dry air, J/(kg K)
const RV_CONST  = 461.5    # gas constant of water vapour, J/(kg K)
const CP_CONST  = 1005.0   # specific heat of dry air, J/(kg K)
const ISOTHERMS      = -120.0:10.0:60.0   # °C
const DRY_ADIABATS   = -40.0:10.0:120.0   # potential temperature, °C
const MOIST_ADIABATS = -5.0:5.0:35.0      # temperature at the bottom edge, °C
const MIXING_RATIOS  = [2.0, 4.0, 8.0, 12.0, 20.0]  # g/kg
const MIXING_TOP_HPA = 600.0              # mixing-ratio lines are drawn below this level
const STANDARD_LEVELS = [1000.0, 925.0, 850.0, 700.0, 500.0, 400.0, 300.0, 200.0, 100.0]
const TEMP_TICK_STEP  = 10.0

# Skewed temperature coordinate and vertical coordinate (surface at the bottom)
skew_x(t_c, p_hpa) = t_c + SKEW * log10(1000.0 / p_hpa)
y_p(p_hpa)         = -log10(p_hpa)

# Saturation vapour pressure (Bolton 1980, hPa) and saturation mixing ratio (g/kg)
sat_es(t_c)        = 6.112 * exp(17.67 * t_c / (t_c + 243.5))
ws_sat(t_c, p_hpa) = 622.0 * sat_es(t_c) / (p_hpa - sat_es(t_c))

# Pseudo-adiabatic lapse rate dT/dP in K/hPa
function moist_lapse(t_k, p_hpa)
    ws = max(0.0, ws_sat(t_k - 273.15, p_hpa) / 1000.0)
    return (RD_CONST * t_k + LV_CONST * ws) /
           (p_hpa * (CP_CONST + LV_CONST^2 * ws / (RV_CONST * t_k^2)))
end

# Temperatures (K) of a saturated parcel lifted from (t0_k, p0) through the levels ps
function moist_path(t0_k, p0, ps)
    out, t_k, prev = Float64[], t0_k, p0
    for p in ps
        t_k += moist_lapse(t_k, prev) * (p - prev)
        prev = p
        push!(out, t_k)
    end
    return out
end

# Linear interpolation of vs over the ascending coordinate ys
function lerp_at(y, ys, vs)
    i = clamp(searchsortedlast(ys, y), 1, length(ys) - 1)
    return vs[i] + (y - ys[i]) / (ys[i + 1] - ys[i]) * (vs[i + 1] - vs[i])
end

# Columns: set these to your table's column names
const PRESSURE    = "Pressure (hPa)"      # role: pressure
const TEMPERATURE = "Temperature (°C)"    # role: temperature
const DEWPOINT    = "Dewpoint (°C)"       # role: dewpoint

# Data: replace this block with your own table, for example df = CSV.read("sounding.csv", DataFrame)
# Tropical convective sounding, 20 levels from the surface to the lower stratosphere
df = DataFrame(
    PRESSURE => [1000.0, 950.0, 925.0, 900.0, 850.0, 800.0, 750.0, 700.0, 650.0, 600.0,
                 550.0, 500.0, 450.0, 400.0, 350.0, 300.0, 250.0, 200.0, 150.0, 100.0],
    TEMPERATURE => [28.4, 25.6, 23.8, 21.6, 17.2, 12.4, 8.0, 3.2, -1.8, -7.2,
                    -12.8, -19.2, -25.6, -33.2, -41.6, -50.4, -59.2, -65.8, -68.4, -72.6],
    DEWPOINT => [24.8, 21.4, 19.6, 16.8, 10.4, 5.2, -0.8, -8.4, -15.2, -22.6,
                 -30.2, -38.4, -46.8, -52.6, -58.8, -63.2, -68.4, -72.0, -74.2, -77.6],
)

# Plot: reads only df and the constants above
obs    = sort(dropmissing(df, PRESSURE), PRESSURE; rev = true)
p_obs  = Float64.(obs[!, PRESSURE])
t_obs  = Float64.(coalesce.(obs[!, TEMPERATURE], NaN))
td_obs = Float64.(coalesce.(obs[!, DEWPOINT], NaN))
env    = dropmissing(obs, [PRESSURE, TEMPERATURE])

p_surf, p_top = maximum(p_obs), minimum(p_obs)
pad     = 0.03   # decades of room beyond the first and last level
p_bot   = p_surf * 10^pad
p_edge  = p_top / 10^pad
p_ref   = exp10.(range(log10(p_bot), log10(p_edge); length = 300))
p_fine  = exp10.(range(log10(p_surf), log10(p_top); length = 300))

x_obs   = skew_x.(t_obs, p_obs)
xd_obs  = skew_x.(td_obs, p_obs)
x_lo    = minimum(filter(isfinite, vcat(x_obs, xd_obs))) - 8.0
x_hi    = maximum(filter(isfinite, x_obs)) + 22.0

# Lifted parcel from the surface: dry adiabat up to the LCL (Bolton 1980), then pseudo-adiabat
t_s_k   = t_obs[1] + 273.15
td_s_k  = td_obs[1] + 273.15
t_lcl_k = 56.0 + 1.0 / (1.0 / (td_s_k - 56.0) + log(t_s_k / td_s_k) / 800.0)
p_lcl   = p_surf * (t_lcl_k / t_s_k)^(CP_CONST / RD_CONST)
below   = p_fine .>= p_lcl
parcel_t = vcat(
    t_s_k .* (p_fine[below] ./ p_surf) .^ (RD_CONST / CP_CONST),
    moist_path(t_lcl_k, p_lcl, p_fine[.!below]),
) .- 273.15
parcel_x = skew_x.(parcel_t, p_fine)
env_t    = [lerp_at(y_p(p), y_p.(env[!, PRESSURE]), Float64.(env[!, TEMPERATURE])) for p in p_fine]
buoyant  = parcel_t .> env_t

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = "skewt-logp-atmospheric · julia · makie · anyplot.ai",
    titlesize         = 20,
    titlecolor        = INK,
    xlabel            = TEMPERATURE,
    ylabel            = PRESSURE,
    xlabelsize        = 14,
    ylabelsize        = 14,
    xticklabelsize    = 12,
    yticklabelsize    = 12,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    xtickcolor        = INK_SOFT,
    ytickcolor        = INK_SOFT,
    backgroundcolor   = PAGE_BG,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    topspinevisible   = false,
    rightspinevisible = false,
    xgridvisible      = false,
    ygridvisible      = false,
)

# Vertical axis: log pressure, surface at the bottom
ylims!(ax, y_p(p_bot), y_p(p_edge))
levels = filter(p -> p_top <= p <= p_surf, STANDARD_LEVELS)
ax.yticks = (y_p.(levels), string.(Int.(levels)))

# Horizontal axis: ticks sit where each isotherm meets the bottom edge
xlims!(ax, x_lo, x_hi)
tick_t = filter(t -> x_lo <= skew_x(t, p_bot) <= x_hi, collect(-100.0:TEMP_TICK_STEP:100.0))
ax.xticks = (skew_x.(tick_t, p_bot), string.(Int.(tick_t)) .* "°")

# Reference families: the Imprint blue, cyan and rose, each with its own line style, lighter than the profiles
ref_alpha  = THEME == "light" ? 0.60f0 : 0.75f0
dry_col    = RGBAf(IMPRINT_PALETTE[3].r, IMPRINT_PALETTE[3].g, IMPRINT_PALETTE[3].b, ref_alpha)
moist_col  = RGBAf(IMPRINT_PALETTE[6].r, IMPRINT_PALETTE[6].g, IMPRINT_PALETTE[6].b, ref_alpha)
mixing_alpha = THEME == "light" ? 0.60f0 : 1.0f0   # dotted and low-luminance, so opaque on the dark page
mixing_col = RGBAf(IMPRINT_PALETTE[7].r, IMPRINT_PALETTE[7].g, IMPRINT_PALETTE[7].b, mixing_alpha)
iso_col    = RGBAf(INK_SOFT.r, INK_SOFT.g, INK_SOFT.b, 0.30f0)

for p in levels
    hlines!(ax, y_p(p); color = RGBAf(INK.r, INK.g, INK.b, 0.12f0), linewidth = 0.8)
end

for t0 in ISOTHERMS
    lines!(ax, skew_x.(t0, p_ref), y_p.(p_ref); color = iso_col, linewidth = 1.0)
end

for (i, theta_c) in enumerate(DRY_ADIABATS)
    t_dry = (theta_c + 273.15) .* (p_ref ./ 1000.0) .^ (RD_CONST / CP_CONST) .- 273.15
    lines!(ax, skew_x.(t_dry, p_ref), y_p.(p_ref); color = dry_col, linewidth = 1.5,
           linestyle = :dash, label = i == 1 ? "Dry adiabat" : nothing)
end

for (i, t0_c) in enumerate(MOIST_ADIABATS)
    t_moist = vcat(t0_c + 273.15, moist_path(t0_c + 273.15, p_ref[1], p_ref[2:end])) .- 273.15
    lines!(ax, skew_x.(t_moist, p_ref), y_p.(p_ref); color = moist_col, linewidth = 1.5,
           linestyle = :dashdot, label = i == 1 ? "Moist adiabat" : nothing)
end

p_mix = p_ref[p_ref .>= MIXING_TOP_HPA]
for (i, w_gkg) in enumerate(MIXING_RATIOS)
    e_hpa = w_gkg .* p_mix ./ (622.0 + w_gkg)
    t_mix = 243.5 .* log.(e_hpa ./ 6.112) ./ (17.67 .- log.(e_hpa ./ 6.112))
    lines!(ax, skew_x.(t_mix, p_mix), y_p.(p_mix); color = mixing_col, linewidth = 2.2,
           linestyle = :dot, label = i == 1 ? "Mixing ratio (g/kg)" : nothing)
    text!(ax, skew_x(t_mix[end], p_mix[end]), y_p(p_mix[end]);
          text = string(Int(w_gkg)), fontsize = 12, color = INK_SOFT, align = (:center, :bottom))
end

# CAPE: where the drawn parcel path is warmer than the environment
cape_col = RGBAf(IMPRINT_PALETTE[5].r, IMPRINT_PALETTE[5].g, IMPRINT_PALETTE[5].b, 0.45f0)
env_x    = skew_x.(env_t, p_fine)
runs     = findall(diff(vcat(false, buoyant, false)) .!= 0)
for k in 1:2:length(runs)
    idx = runs[k]:(runs[k + 1] - 1)
    poly!(ax, Point2f.(vcat(parcel_x[idx], reverse(env_x[idx])), vcat(y_p.(p_fine[idx]), reverse(y_p.(p_fine[idx]))));
          color = cape_col, strokewidth = 0, label = k == 1 ? "CAPE" : nothing)
end

lines!(ax, parcel_x, y_p.(p_fine);
       color = IMPRINT_PALETTE[4], linewidth = 2.5, linestyle = :dashdotdot, label = "Lifted parcel")

# LCL marker, label to the right where the temperature profile is not
scatter!(ax, [skew_x(t_lcl_k - 273.15, p_lcl)], [y_p(p_lcl)];
         color = IMPRINT_PALETTE[4], markersize = 12, marker = :diamond, strokewidth = 0)
text!(ax, skew_x(t_lcl_k - 273.15, p_lcl) + 5.0, y_p(p_lcl);
      text = "LCL", fontsize = 12, color = INK, align = (:left, :center))

# Sounding profiles
lines!(ax, x_obs, y_p.(p_obs); color = IMPRINT_PALETTE[1], linewidth = 3.5, label = "Temperature")
scatter!(ax, x_obs, y_p.(p_obs); color = IMPRINT_PALETTE[1], markersize = 7, strokewidth = 0)
lines!(ax, xd_obs, y_p.(p_obs); color = IMPRINT_PALETTE[2], linewidth = 3.5, linestyle = :dash,
       label = "Dewpoint")
scatter!(ax, xd_obs, y_p.(p_obs); color = IMPRINT_PALETTE[2], markersize = 7, strokewidth = 0)

axislegend(ax;
    position        = :rt,
    backgroundcolor = ELEVATED_BG,
    labelcolor      = INK,
    framecolor      = INK_SOFT,
    framewidth      = 0.8,
    labelsize       = 12,
)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
