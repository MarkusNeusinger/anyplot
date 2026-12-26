# line-training-load-pmc: Training Load Performance Management Chart

## Description

A Performance Management Chart (PMC), popularized by TrainingPeaks, summarizes an endurance athlete's training history on a single shared time axis. Two exponentially-smoothed lines track Chronic Training Load (CTL, "fitness", ~42-day time constant) and Acute Training Load (ATL, "fatigue", ~7-day time constant), while a filled area or band shows Training Stress Balance (TSB, "form" = CTL − ATL) above and below a zero baseline. Daily Training Stress Score (TSS) values appear as points or thin vertical bars, giving the raw daily training load behind the smoothed trends. The chart reveals whether an athlete is building fitness, accumulating fatigue, or freshening up (positive form) for a target event.

## Applications

- Coaches periodizing an athlete's season to peak fitness while managing fatigue before a key race
- Cyclists and runners deciding rest vs. overload by reading current form (TSB) against rising fitness (CTL)
- Sports scientists studying training monotony, ramp rate, and injury/overtraining risk from acute:chronic load
- Self-coached endurance athletes tracking long-term progression and taper timing across a training block

## Data

- `date` (datetime) - Calendar day across the training period, one row per day
- `tss` (numeric) - Daily Training Stress Score, the raw load for that day (0 on rest days)
- `ctl` (numeric) - Chronic Training Load / fitness, ~42-day exponentially weighted average of TSS
- `atl` (numeric) - Acute Training Load / fatigue, ~7-day exponentially weighted average of TSS
- `tsb` (numeric) - Training Stress Balance / form, computed as previous-day CTL minus previous-day ATL
- Size: 90-365 daily points (a typical training block or full season)
- Example: One athlete's daily TSS over a 6-12 month build, with CTL/ATL/TSB derived via standard EWMA formulas

## Notes

- Plot CTL and ATL as smooth lines on the primary axis (e.g. blue for fitness, purple/magenta for fatigue); CTL should look smoother and lag ATL
- Render TSB as a filled area or band relative to a zero baseline, ideally two-toned (positive form = fresh/blue, negative = fatigued/red); it may sit on a secondary axis since it oscillates around zero
- If CTL and ATL are computed from the TSS, 42 and 7 days are time constants: each day the average moves 1/42 or 1/7 of the way from its last value to that day's TSS, or the nearly equal 1 − exp(−1/N). An average with a span of N days, 2/(N + 1), reacts about twice as fast and gives other values
- Draw daily TSS at its true values as light points or thin bars that read as the raw input without dominating: behind the lines on the load axis, where hard days rise above CTL and ATL, or on a labeled TSS axis of their own, behind the lines or in a strip below them; never cut off at a limit
- Keep a single shared time (date) x-axis; use a clear legend distinguishing Fitness (CTL), Fatigue (ATL), Form (TSB), and daily TSS
- A horizontal reference line at TSB = 0 helps separate "fresh/positive form" from "fatigued/negative form"
- If the library supports it, a secondary y-axis for TSB keeps it readable against the larger CTL/ATL magnitudes; otherwise scale all series onto one axis

## What a good version looks like

- A good version shows: CTL and ATL as two lines at their daily values over one shared date axis, the CTL line visibly smoother and lagging behind the spikier ATL line, as the Notes ask.
- A good version shows: TSB as a filled area or band relative to a zero baseline, as the Notes ask, ideally two-toned so that positive and negative form differ in color, with both fills recognizable in both themes and a zero reference line, if drawn, visible against them.
- A good version shows: the daily TSS values as light points or thin bars behind the lines or in a strip below them, as the Notes ask, at their dates and true values on an axis that is labeled for them, reading as the raw input without dominating the smoothed lines.
- A good version shows: a legend that distinguishes Fitness (CTL), Fatigue (ATL), Form (TSB) and daily TSS, as the Notes ask.
- A good version shows: TSB on a secondary y axis or on the same axis as the other series, as the Notes allow, with each y axis labeled for what it carries so the form values are not read against the load scale by mistake.
- Expected, not a defect: an ATL line that spikes above CTL, negative form through most of a build that turns positive only in a taper or rest period, gaps or zeros in the daily TSS on rest days, daily TSS scattered widely and rising well above the lines on hard days, and CTL climbing from a low start.
