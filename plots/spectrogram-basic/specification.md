# spectrogram-basic: Spectrogram Time-Frequency Heatmap

## Description

A spectrogram displaying time-frequency representation of a signal as a heatmap. It shows how the frequency content of a signal changes over time, with color intensity representing the amplitude or power at each time-frequency point. Essential for analyzing non-stationary signals where frequency characteristics vary, revealing patterns invisible in time-domain or frequency-domain views alone.

## Applications

- Audio analysis including speech recognition and music processing
- Vibration monitoring for machinery health and fault detection
- Seismic data analysis for earthquake and geological studies
- Biomedical signal processing such as EEG and ECG analysis

## Data

- `signal` (numeric array) - time-domain signal values
- `sample_rate` (numeric) - sampling frequency in Hz
- Size: several thousand to about 50,000 samples, so that both axes are finely resolved
- Example: an invented recording of one real kind of source, named in the title or subtitle, with the pitches, harmonics, pulses or pauses that are believable for that source, over a fainter background noise

## Notes

- Use a sequential colormap, so that a stronger magnitude always stands out more from the page
- Include a color bar that names the quantity and its unit; decibels are usual and read best with the strongest level at 0 dB or with a label that says what 0 dB stands for (such as dB re peak); an absolute power density keeps its "per Hz", as in dB/Hz or dB re 1 µV²/Hz
- Label the axes with their units: time on the x-axis, frequency on the y-axis, in units that suit the signal (such as ms, s or min; Hz or kHz)
- A linear frequency axis is the usual choice; a logarithmic one suits signals that are read in octaves, such as musical notes, and then starts above 0 Hz
- Window size and overlap affect time-frequency resolution trade-off

## What a good version looks like

- A good version shows: time on the x axis and frequency on the y axis, each with its unit and enough round ticks to read a value off, and every cell at its frequency and at the time of its window's center; the signal is not squeezed into the bottom of the frequency axis, and a logarithmic axis has ticks that show it.
- A good version shows: a sequential colormap for the magnitude and a color bar that names the quantity and its unit, in decibels where that scale is used.
- A good version shows: a magnitude range on which most of the background noise, where there is any, lies in the lower half of the color scale, the strong components stand out clearly from it, and weaker components, where the signal has any, still show instead of vanishing into a uniform field.
- A good version shows: a window that fits the signal, so that its main features come out clearly, not as coarse blocks: for example a steady tone as a narrow line, a sweep as a continuous track, or a quick pulse as a narrow mark in time.
- A good version shows: the basic variant's single time-frequency image: besides the color bar the Notes ask for, no waveform or spectrum panel alongside, reference lines or frequency markers, highlighted regions or bands, callouts on components, or overlaid tracks.
- Expected, not a defect: a little smearing of sharp events along time or of pure tones along frequency (the resolution trade-off the Notes name), a noise floor filling the background, quiet regions near the low end of the scale, vertical streaks at abrupt onsets, and a short empty strip at either end of the time axis.
