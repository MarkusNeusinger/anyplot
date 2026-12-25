# spectrum-basic: Frequency Spectrum Plot

## Description

A frequency spectrum plot shows how the amplitude or power of a signal is spread over frequency: the signal over time, taken apart into the frequencies it consists of. Tones stand out as narrow peaks, resonances as wider humps, and everything else forms the noise floor below them. It is a basic tool of signal processing, audio engineering and vibration analysis.

## Applications

- Analyzing audio signals to identify frequency content such as musical notes, speech formants, or noise interference
- Detecting machinery vibration patterns and identifying potential mechanical faults based on characteristic frequencies
- Examining electrical signals to find interference frequencies or verify filter performance

## Data

- `frequency` (numeric) - frequency of each bin, in Hz or a multiple of it, typically from an FFT
- `amplitude` (numeric) - amplitude, power or power density at each frequency, in a linear unit or in dB
- Size: 256-4096 frequency bins, over a band that starts where the source has something to show, so that on a logarithmic axis a few empty bins do not take most of the width
- Example: the FFT spectrum of one believable source, from a single record or averaged, with peaks where that source puts them (a fundamental with harmonics, a line with sidebands, a resonance hump) and the noise floor of that source, flat or sloping, rather than a few unrelated sines in white noise

## Notes

- Use a linear frequency axis for a limited band, where harmonics and sidebands stand at equal distances, and a logarithmic one where the band spans several decades, as the audible range does
- A dB scale shows weak components beside strong ones. In an amplitude or power spectrum the height of a peak is the level of its tone; in a power spectral density, per Hz, the height of the floor is the level of the noise, whatever the bin width. The axis label says which of the two is drawn
- Label both axes with the quantity and its unit: frequency in Hz or a multiple of it, amplitude in its linear unit or in dB with the reference that 0 dB stands for, such as "dB re 1 µg" or "dBFS". The example names its reference; for a given table with plain dB, keep dB and do not invent one
- Consider marking the dominant peaks with their frequency; a name beside it, such as the machine part a peak belongs to, comes from the data

## What a good version looks like

- A good version shows: frequency on the x axis, amplitude or power on the y axis, the spectrum drawn as a line, a filled line or thin stems with every bin at its own frequency and amplitude; on a dB axis a fill or stem reaches from the spectrum down to the bottom of the plot, not to a 0 dB line above or inside it.
- A good version shows: axis labels that name each quantity and its unit, with the reference of a dB scale where it is known, as the Notes ask, and a frequency axis that is linear for a limited band or logarithmic for a wide one, with ticks that show it.
- A good version shows: the dominant components standing out from the noise floor, as narrow peaks for tones or wider humps for resonances and bands, on an amplitude range that shows them and the floor together, where the signal has both; if the plot names the source or its parts, the frequencies fit those names.
- A good version shows: peak highlights or annotations, if drawn as the Notes suggest, each sitting at its peak with its frequency written next to it rather than in a legend, and kept to the dominant components.
- A good version shows: the basic variant's single spectrum: besides the peak highlights or annotations the Notes allow, no second signal or overlaid spectrum, reference or threshold lines, highlighted bands, further callouts, or waveform or spectrogram panel alongside.
- Expected, not a defect: a noise floor that is jagged from a single record or calm after averaging, skirts at the base of a peak from leakage, harmonics at multiples of a fundamental, long strokes between the few low bins and a dense block of high bins on a logarithmic axis, and a plot area mostly taken up by the floor.
