# candlestick-volume-profile: Candlestick Chart with Volume Profile (Volume by Price)

## Description

Candlesticks show the price of an instrument over time, and a horizontal histogram on the same price axis shows how much volume was traded at each price level over the whole period. The longest bar marks the point of control, the price level with the most volume, and the value area around it holds about 70 percent of the volume. Traders and market analysts read it to see at which prices most of the trading took place and which levels the price passed through quickly.

## Applications

- Finding price levels of a share with heavy past trading, as possible support or resistance
- Studying at which prices most of a commodity future, such as wheat or natural gas, changed hands during a season
- Checking around which rate a cryptocurrency settled after a sharp move
- Teaching the difference between volume over time and volume by price in a finance course

## Data

- `date` (date) - the trading day, for example 2024-03-04
- `open` (numeric) - opening price, for example 101.20
- `high` (numeric) - highest price of the day, for example 103.80
- `low` (numeric) - lowest price of the day, for example 100.60
- `close` (numeric) - closing price, for example 103.10
- `volume` (numeric) - units traded on that day, for example 1,800,000 shares
- Size: 60 to 120 rows, one per trading day, grouped into 20 to 40 price bins
- Example: an invented share or contract with rising and falling days, a stretch where the price moves sideways and a sharp move through other levels; the price bins, the point of control and the value area are calculated and are not columns

## Notes

- Candles and histogram share one price axis: each bar covers exactly the price range of its bin, so it can be read straight across to the candles
- The bins have equal height and run from the lowest low to the highest high. A bin without volume stays in place without a bar
- A daily row does not say at which price the volume was traded, so the volume of a day is spread evenly from its low to its high and split over the bins by overlap. A day whose low equals its high puts all its volume into the one bin that holds that price (a price on the edge between two bins goes to the upper one, the highest high to the top bin). The bars add up to the total volume
- All bars start at zero volume on one common edge, left or right (either is fine), and their lengths are in proportion to the volume. The longest bar takes about a quarter to a third of the plot width
- The candles stay readable: the bars lie behind them, translucent enough that the candles keep their colors, or in a strip of their own beside them sharing the price axis, never on top. Both layouts are fine
- Up and down candles take two different colors, which a legend names; a close equal to the open counts as up. The histogram has one color that is neither of the two candle colors. Bars inside the value area are stronger in tone (the same color, more opaque) than bars outside, and a legend or label names the value area
- The bar of the point of control stands out from the other value-area bars (a stronger tone, an outline or a label), and a line at the middle of its bin runs across the candles, labeled with the price and its unit, for example "POC 102.40 USD", in the margin or another spot clear of candles and bars. If two bins share the largest volume, the one whose middle is nearer to the middle of the price range counts, and if both are equally near, the lower one (rule from https://toslc.thinkorswim.com/center/reference/Tech-Indicators/studies-library/V-Z/VolumeProfile)
- The value area is one unbroken price range. It starts with the point of control and adds the larger of the two neighboring bins, the next bin above or below the current range, until about 70 percent of the volume is inside; when one side has no bin left, the other side is added. If both are equal, the one whose middle is closer to the point of control is added, and if both are equally close, the one above. Stopping at the first range that reaches 70 percent and stopping at the last range that stays at or below it are both in use and both are fine, so the plot states the share that is inside, for example "Value area 70.4 % of volume"
- Lines at the upper and lower edge of the value area are allowed but not required
- The price axis fits the candles and does not start at zero; its title names the price and its unit. The volume scale can be read from a small axis or from the value at the longest bar
- Check values: bins with the volumes 10, 20, 50, 100, 60, 40 and 20, from the lowest price to the highest, have their point of control in the fourth bin, and the value area covers the third to the fifth bin with 210 of 300, exactly 70 percent (method: https://www.tradingview.com/support/solutions/43000502040-volume-profile-indicators-basic-concepts/). In a grid of bins 99 to 101, 101 to 103 and 103 to 105, a day with low 100, high 104 and volume 1,000 gives 250, 500 and 250 to the three bins
- Differs from the existing `candlestick-volume` spec, which shows the volume of each day in a pane below the candles, and from `depth-order-book`, which shows open orders at one moment and not completed trades
- Reference: https://www.tradingview.com/support/solutions/43000502040-volume-profile-indicators-basic-concepts/

## What a good version looks like

- A good version shows: one candle per day, body from open to close and wick from low to high, on a price axis that fits the candles, up and down days in two colors, every candle readable beside or in front of the histogram.
- A good version shows: one horizontal bar per price bin on the candles' price axis, each covering exactly its bin's price range and starting at one common zero edge, where a bin is empty, its slot left empty in place.
- A good version shows: the histogram in one color that is neither candle color, value-area bars, one unbroken range around the point of control, stronger in tone than the bars outside, and a legend or label naming the value area with its share of the volume.
- A good version shows: the point-of-control bar standing out and a line at the middle of its bin running across the candles, labeled with its price and unit, and a volume scale readable from a small axis or the longest bar's value.
- Expected, not a defect: a profile with several peaks, empty slots in price ranges the price crossed quickly, a value area holding a little more or less than 70 percent, gaps at weekends and candles whose body collapses to a line.
