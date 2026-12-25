# swimmer-clinical-timeline: Swimmer Plot for Clinical Trial Timelines

## Description

A swimmer plot displays individual patient timelines as horizontal bars, commonly used in clinical oncology to visualize treatment duration, response events, and disease progression across a study cohort. Each bar represents one patient, typically sorted by treatment duration, with symbols or color changes marking key clinical events such as partial response, complete response, or progressive disease. This plot is standard in clinical trial publications and regulatory submissions for conveying patient-level longitudinal outcomes at a glance.

## Applications

- Visualizing treatment response timelines for patients in an oncology drug trial, showing when each patient achieved response or experienced progression
- Showing how long each patient of an early-phase study stayed on treatment, and which dose levels, arms or disease subtypes the longest bars come from
- Presenting patient-level safety and efficacy data in regulatory submission documents and medical conference posters

## Data

- `patient_id` (string) - Unique identifier for each patient (e.g., "PT-001"); one row per clinical event of a patient, or one row for a patient without events
- `duration` (numeric) - Length of the patient's bar in one time unit such as weeks or months, from the patient's own start: time on treatment, or time on study with the follow-up after it; the same measure for all patients and the same value on every row of a patient
- `event_time` (numeric) - the time of the row's clinical event on the duration's scale, empty on a row without an event; it can lie after the end of the bar where the bar measures time on treatment
- `event_type` (categorical) - the kind of the row's event in the trial's own terms, for example "partial_response", "complete_response", "progressive_disease", "adverse_event", "discontinued", "death" or "ongoing" (the time that the bar measures is still running at data cutoff, for example still on treatment); empty on a row without an event
- `event_label` (string, optional) - a short label for the event
- `group` (categorical, optional) - Treatment arm or patient subgroup for color coding
- Size: 15-60 patients (typical clinical study cohort)
- Example: an invented trial of about 20 to 30 patients, in any disease where patients are followed one by one, grouped as its design asks (arms, dose levels, disease subtypes or a single group), with several kinds of events and some patients still on treatment

## Notes

- Bars are horizontal and sorted by duration, with the longest at the top or at the bottom: over all patients, or within each group when the groups are drawn as separate, labeled blocks
- Every event is marked at its time in its patient's row, with a distinct symbol for each event type (for example a triangle for partial response, a star for complete response, a diamond for progression); where two events nearly coincide, both stay recognizable and neither moves along the time axis
- In invented data, tumor events follow the clinical order and the pace of scans: any partial response before a complete one, both before progression, no response before about week 4, and no two of these only days apart. A real table keeps its dates. A bar may end at progression or run on after it
- Patients whose bar still runs at data cutoff (still on treatment, or on study where the bar measures that) are set apart by an arrow or an open-ended bar. Every bar starts at the patient's own first day, so the cutoff lies at the end of each ongoing bar, and one cutoff line for all would be wrong
- A median duration or a response rate is optional. Where some patients are ongoing, a median counts them as censored and says so, for example "median 28 weeks (Kaplan-Meier)", or its label says that it is only the median time observed so far
- Bars are colored by treatment arm or response status where the data has groups, and a legend or a short caption explains every event symbol, the ongoing mark and the colors
- Patient IDs stand on the y-axis, and the x-axis title says what the bars measure and in which unit, for example "Time on treatment (weeks)" or "Time on study (months)"

## What a good version looks like

- A good version shows: one horizontal bar per patient, each on its own row with the patient ID on the y axis, as the Notes ask, running from time zero to the patient's duration on a shared time axis, so bar length is time on study or treatment.
- A good version shows: bars sorted by duration, with the longest at the top or at the bottom, over all patients or within each group where the groups form labeled blocks.
- A good version shows: a distinct marker for each event type at the event's time in its patient's row, clear against the bar in both themes. Where two events fall at nearly the same time, both stay recognizable, for example by a small vertical shift within the row, and neither moves along the time axis.
- A good version shows: patients whose bar is still running at data cutoff, on treatment or on study as the bar measures, set apart by an arrow at the end of the bar or an open-ended bar, as the Notes ask, so an ongoing bar is not read as a completed one.
- A good version shows: bars color-coded by treatment arm or response status where the data has groups, and a legend or a short caption that explains every event symbol, the ongoing mark and the color coding, as the Notes ask.
- Expected, not a defect: bars of very different length, short bars that are still ongoing, finished bars with nothing marked at their end, patients with an empty row, markers that line up at the assessment weeks or sit close together as long as each can be recognized, and groups of unequal size.
