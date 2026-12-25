# spectrum-basic: Frequency Spectrum Plot

## Description

A frequency spectrum plot shows how the amplitude or power of a signal is spread over frequency: the signal over time, taken apart into the frequencies it consists of. Tones stand out as narrow peaks, resonances as wider humps, and the broadband rest, often called the noise floor, lies below them. It is a basic tool of signal processing, audio engineering and vibration analysis.

## Applications

- Analyzing audio signals to identify frequency content such as musical notes, speech formants, or noise interference
- Detecting machinery vibration patterns and identifying potential mechanical faults based on characteristic frequencies
- Examining electrical signals to find interference frequencies or verify filter performance

## Data

- `frequency` (numeric) - frequency of each bin, in Hz or another unit of frequency such as kHz, typically from an FFT
- `amplitude` (numeric) - amplitude, power or spectral density at each frequency, in a linear unit or in dB
- Size: 256-4096 frequency bins; for a logarithmic axis the band starts near enough to the lowest component, or to a floor that rises toward low frequencies, that a few bins of plain noise do not take most of the width
- Example: the FFT spectrum of one believable source, from a single record or averaged, with peaks or humps where that source puts them (a fundamental with harmonics, a line with sidebands, a resonance) over its noise floor, flat or sloping, where it has one, rather than a few unrelated sines in white noise

## Notes

- Use a linear frequency axis for a limited band, which may start at 0 Hz, where harmonics and sidebands stand at equal distances, and a logarithmic one for several decades, as in the audible range; in between, either works. A 0 Hz bin has no place on a logarithmic axis and is left out there
- A dB scale shows weak components beside strong ones. In an amplitude or power spectrum the height of a peak is the level of its tone; in a power spectral density, per Hz, the height of the floor is the level of the noise, whatever the bin width. The axis label says which it is, if the data tell
- Label both axes with the quantity and its unit: frequency in Hz, kHz or similar, amplitude in its linear unit or in dB with the reference that 0 dB stands for, such as "dB re 20 µPa" or "dBFS". Invented data name their reference; where a given table has plain dB, keep dB and do not invent one
- Consider marking the dominant peaks with their frequency; a name beside it, such as the machine part a peak belongs to, comes from the data

## What a good version looks like

- A good version shows: frequency on the x axis, amplitude or power on the y axis, the spectrum drawn as a line, a filled line or thin stems with every bin at its own frequency and amplitude; on a dB or logarithmic amplitude axis a fill or stem reaches down to the bottom of the plot, not to a 0 dB line higher up.
- A good version shows: axis labels that name each quantity and its unit, with the reference of a dB scale unless the source of the data leaves it open, and a linear or logarithmic frequency axis that suits the band as the Notes describe, with ticks that show which it is.
- A good version shows: the dominant components standing out, as narrow peaks for tones or wider humps for resonances and other broad components, on an amplitude range that shows them and, on a dB axis, the noise floor below them; if the plot names the source or its parts, the frequencies are plausible for those names.
- A good version shows: peak highlights or annotations, if drawn as the Notes suggest, each sitting at its peak with its frequency written next to it rather than in a legend, and kept to the dominant components.
- A good version shows: the basic variant's single spectrum: besides the peak highlights or annotations the Notes allow, no second signal or overlaid spectrum, reference or threshold lines, highlighted bands, further callouts, or waveform or spectrogram panel alongside.
- Expected, not a defect: a noise floor that is jagged from a single record or smooth after averaging, skirts at the base of a peak from leakage, on a logarithmic frequency axis long strokes between the few low bins, low tones that look wide and a dense block of high bins, and a plot area mostly taken up by the floor.
