# guitar-chord-chart: Guitar Chord Diagrams with Finger Positions on a Fretboard Grid

## Description

A guitar chord diagram is a small picture of one section of a guitar neck, usually its upper end: six vertical strings, a few horizontal frets, and dots that show where the fingers press to play one chord. Circles and crosses above the grid mark the strings that ring open or stay silent, and a thick bar marks a barre, where one finger presses several strings at the same fret. Several diagrams of the same size form a chord chart, which guitar players, teachers and authors of song sheets use to learn, compare and write down chords.

## Applications

- Teaching the first open chords in a guitar course
- Printing the chords a song needs above its lyrics in a songbook
- Making a reference poster of the chords of one key, or of one root note in several qualities
- Comparing an open chord with its barre version higher up the neck

## Data

- `chord` (string) - name of the chord, different for every diagram, for example C, C♯m or E (barre)
- `string` (integer, 6 to 1) - the string, where 6 is the low E string and 1 the high E string
- `fret` (integer) - the fret that is pressed, 0 for an open string, -1 for a string that is not played
- `finger` (integer, 1 to 4, optional) - 1 index, 2 middle, 3 ring, 4 little finger; empty for a string that is open or not played
- Size: 6 to 12 chords with six rows each, among them at least one barre chord, one chord with an unplayed string and one chord that needs a fret number
- Example: the open C chord as the rows `C,6,-1,`; `C,5,3,3`; `C,4,2,2`; `C,3,0,`; `C,2,1,1`; `C,1,0,`; the choice of the other chords is free, for example G, D, Am, Em, the barre chords F and B♭, and C♯m at fret 4
- A barre is not a column: it follows from one finger that presses several strings at the same fret

## Notes

- Draw the chords as a grid of small multiples: every diagram has the same size and the same number of frets, 4 or 5 (the implementation picks one), and its chord name centered above the middle of its six strings, also where a fret number takes room beside the grid
- The low E string (6) is the leftmost vertical line and the high E string (1) the rightmost; the six string lines run from the top line of the grid to its bottom fret line, and the fret lines span from string 6 to string 1 and end there
- A chord whose highest pressed fret fits the grid counted from the nut starts at the nut, drawn as a top line clearly thicker than the fret lines, and the space right below it is fret 1
- Any other chord starts at its lowest pressed fret: its top line is as thin as the other fret lines, and the number of that fret stands outside the grid next to the first space, on its left or right side, for example `4 fr`; it labels the space, not a line, stands clear of the rounded end of a barre, and no other fret is numbered
- Each dot sits centered on its string line, in the middle of the space of its fret between two fret lines, never on a fret line; dots and barres are smaller than their space and stay clear of the fret lines above and below. This holds for the thick top line too: at fret 1 a gap that shows at normal size keeps dots and barres from looking attached to it
- Every string shows exactly one state: a hollow circle above the top line when it is open, a cross above the top line when it is not played, or a dot or barre in the grid when it is pressed (a string under a barre whose own dot lies at a higher fret shows that dot as its state); circles and crosses sit centered on their string and clear of both the top line and the chord name
- A barre is one thick bar with rounded ends, centered in the space of its fret, from the first to the last string its finger presses. Each end stops at its string or a little beyond it, clear of the next string line, so the bar never reaches a string that is open or not played, and it replaces the dots of the strings it presses
- In the data, the strings between the two ends of a barre are pressed at the barre's fret or higher, never open or unplayed, and one finger presses only one fret in a chord
- The finger number stands inside each dot and once inside the barre, about in its middle or at its left end, in a color that reads on the dot's fill in both themes. The example data always gives the fingers. Where other data lacks them, every pressed string shows a plain dot, no bar is drawn, and the key explains only the circle and the cross
- Each chord appears in a shape and fingering that players commonly use for it. If a chord appears twice, the names tell the two apart, for example G and G (barre)
- One short key for the whole chart names the four fingers (1 index, 2 middle, 3 ring, 4 little) and says what the hollow circle and the cross mean
- The dots and barres are all in the ink, all in the first Imprint color (brand green), or colored by finger number, with the same Imprint color for the same finger in every diagram and in the key; circles, crosses, strings and the thick top line stay in the ink color, and the fret lines in the same ink or its softer tone
- Where hover text opens, it belongs to the mark under the pointer and names the chord, the string and its state (fret and finger, open, or not played); a barre shows one text along its whole length, with its finger, its fret and the strings it presses. A click on the key either changes nothing or hides and shows all marks of that entry together, for a finger its dots, numbers and barres
- The names of the sounding notes may stand below the strings, one under each sounding string, nothing under a string that is not played, with or without the number of the octave, and spelled as the chord spells them (B♭, not A♯, in the chord B♭ and also in Gm and C7). Sharps and flats use their proper signs, for example C♯m, F♯4 and B♭, never `#` or `b`
- No axes, ticks or gridlines beyond the strings and frets themselves. If the chords belong to a song, the song is invented and named as such; if a key is named, the chords are ones players expect in it, such as B7 in E minor
- Check values: three results that follow from the tuning and the fret data; a chart that shows note names computes them, never hard-coded, and a chart without note names needs no such code. The open strings are E2, A2, D3, G3, B3 and E4 (https://en.wikipedia.org/wiki/Guitar_tunings), and each fret raises the note by one semitone. (1) From string 6 to 1, C (not played, 3, 2, 0, 1, 0) sounds C3, E3, G3, C4, E4. (2) F as a barre chord (1, 3, 3, 2, 1, 1) sounds F2, C3, F3, A3, C4, F4. (3) C♯m (not played, 4, 6, 6, 5, 4) starts at fret 4 with `4 fr` and sounds C♯3, G♯3, C♯4, E4, G♯4. These three are examples and need not appear. Every chord drawn sounds only notes that belong to it. It may leave out a note that players usually drop, mostly the fifth, as in the open C7 (not played, 3, 2, 3, 1, 0), but no other. Its lowest note is the root unless the name says otherwise, as in D/F♯
- Shares only its name with `chord-basic`, which shows flows between groups around a circle; `piano-roll-midi` shows notes over time, and `chessboard-pieces` places pieces on a board
- Reference: https://www.dummies.com/article/academics-the-arts/music/instruments/guitar/how-to-read-a-guitar-chord-diagram-198024/ and https://fachords.com/how-to-read-chords-diagram

## What a good version looks like

- A good version shows: equal-sized diagrams in a tidy grid, each with six vertical strings, low E on the left, the same number of frets, and its chord name centered above it, with no axes or ticks.
- A good version shows: chords that fit from the nut under a top line clearly thicker than the frets, and every other chord under a thin top line with its starting fret, such as 4 fr, beside the first space.
- A good version shows: every dot centered on its string between two fret lines, clear of the thick top line too, with its finger number inside, and every string carrying exactly one state, a dot, the barre, a hollow circle or a cross.
- A good version shows: each barre as one round-ended bar at its fret from the first to the last string its finger presses, numbered once and never reaching an open or unplayed string.
- A good version shows: one key that names the four fingers and explains the circle and the cross, with color, if used, the same for the same finger in every diagram and in the key.
- Expected, not a defect: no axes or ticks, empty fret spaces, dots of different strings in one space, and diagrams that show only part of the neck.
