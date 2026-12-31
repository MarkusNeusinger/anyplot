# sheet-music-melody: Sheet Music with One Melody on a Five-Line Staff

## Description

Sheet music writes a melody as signs on a staff of five horizontal lines: the height of a note head gives the pitch, its place from left to right gives the order in time, and its shape gives the length. This plot draws one melody for one voice in the treble clef, a few measures on each staff, from a plain table of pitches and lengths. Music teachers, students, songbook authors and developers of music tools use such a picture to show, compare and check a tune without opening a notation program.

## Applications

- Printing a short tune in a worksheet, a lesson or a songbook
- Showing what a melody detection or music generation program found, in the form musicians read
- Teaching note names, note lengths and measures with a tune everybody can sing
- Comparing two versions of the same melody, measure by measure

## Data

- `measure` (integer) - the measure the note or rest belongs to, starting at 1
- `beat` (numeric) - where the note or rest starts inside its measure, in quarter notes counted from 1, for example 2.5
- `pitch` (string) - letter, accidental and octave of the sounding note, for example `F#4`, `Bb4` or `C5`; empty for a rest
- `duration` (numeric) - length in quarter notes: 4 whole, 3 dotted half, 2 half, 1.5 dotted quarter, 1 quarter, 0.5 eighth
- Key and time signature are two constants of the chart, not columns, for example D major and 4/4; the time signature counts quarter notes: 2/4, 3/4 or 4/4
- Size: 8 to 16 measures with about 30 to 65 rows and at least three different note lengths, eighth notes among them. Prefer a tune that by itself also has some of these: a dotted note, a rest, an accidental, a note on a ledger line
- Example: the beginning of the Ode to Joy in D major, rows `measure,beat,pitch,duration`: `1,1,F#4,1`; `1,2,F#4,1`; `1,3,G4,1`; `1,4,A4,1`; its fourth measure `4,1,F#4,1.5`; `4,2.5,E4,0.5`; `4,3,E4,2`
- The melody is a real one that many people know by ear: a folk song, a carol, a children's song or a classical theme. It is free of rights everywhere: traditional, or published before 1900 by a composer who died before 1950. No lyrics
- The tune is written note for note as it is known, so choose one whose every note and length is certain. Nothing is added to show one more sign: a tune without a rest has none on the sheet
- Choose a passage that starts on the first beat of a measure and needs no sixteenth note, triplet, tie or slur. The key may be moved so that the notes fit the staff, and a repeat is written out

## Notes

- The name of the tune stands in the title, and its composer and year, or the word traditional with the country, stand small at the right above the first staff
- Each staff has five thin lines at equal distance, drawn in the ink color. The melody runs over 2 to 4 staves with about four measures each; all staves are equally wide, stacked with even gaps, and every measure lies whole on one staff
- The height of a note follows from its letter and octave alone: one step of the scale is half the distance between two lines, counted from E4 on the bottom line. A sharp, flat or natural never changes the height
- Check values, counted in half line distances from the bottom line: E4 is 0, F♯4 is 1, G4 is 2, B4 is 4 on the middle line, F5 is 8 on the top line, D4 is -1 just below the staff, C4 is -2 on the first ledger line, and A3 is -4 on the second ledger line. In every measure the durations add up to the time signature, for example 1.5 + 0.5 + 2 = 4 in the fourth measure of the Ode to Joy; a chart computes both from its data, never hard-coded
- Every staff starts with the treble clef, whose curl circles the second line from below, the line of G4, and which reaches above the top line and below the bottom line. The key signature follows on every staff, the time signature only on the first, as two numbers stacked inside the staff, one in the upper and one in the lower half, never written as a fraction with a slash
- Few fonts contain the clef (U+1D11E). Where the font at hand lacks it, draw it as one smooth curve of your own: never an empty box, never the letter G, and no outline copied from a font file. The same holds for the rests, which may be drawn from simple shapes; sharp, flat and natural may come from the font (U+266F, U+266D, U+266E) or be drawn
- The accidentals of the key signature stand in their usual order and at their usual places in the treble clef: sharps on F5, C5, G5, D5, A4, E5, B4, so that F♯ sits on the top line and C♯ in the third space; flats on B4, E5, A4, D5, G4, C5, F4, so that B♭ sits on the middle line. C major shows no key signature
- `pitch` names the sounding note, and the key signature decides what is printed: inside a measure an accidental stands only where a note differs from the key signature, for example a natural sign before `C5` in D major. An accidental holds for the same letter and octave until the end of its measure, and a later note of that letter and octave in the same measure that returns to the key's pitch carries the sign that restores it
- Note heads are slightly tilted ellipses as high as one space: a note on a line has the line through its middle, a note in a space fills the space between two lines. Heads are filled for quarter and eighth notes and hollow for half and whole notes
- All notes but whole notes have a stem about three and a half spaces long. Notes below the middle line have the stem going up on the right side of the head, notes on or above the middle line have it going down on the left side
- Eighth notes that start in the same quarter beat, at a whole beat and the half beat after it, are joined by one straight beam and share one stem direction, the one the note farther from the middle line would take on its own, and down when they lie equally far on opposite sides of it. Their stems may grow or shrink to meet the beam. A single eighth note has a flag on the right side of its stem, also on a down stem
- A dot stands to the right of its note head, in a space and never on a line: a note in a space has its dot in that space, a note on a line has it in the space above
- An accidental stands to the left of the head it belongs to, at the same height
- Rests have their own signs: a quarter rest and an eighth rest in the middle of the staff, a half rest that sits on the middle line, and a whole rest that hangs from the fourth line from below
- Notes outside the staff get short ledger lines a little wider than the head, one for each line position between the staff and the note and no more: C4 and B3 have one, A3 has two, D4 none; above the staff A5 has one and G5 none
- Thin bar lines separate the measures and span the staff from its bottom to its top line, every staff but the last ends with a thin bar line, and a thin and a thick line end the piece
- From left to right the notes follow their beat. A longer note takes more room than a shorter one, but not in strict proportion, and no head, dot, accidental or rest touches a bar line, the key or time signature, or its neighbor
- The notation is drawn in the ink color of the theme, as printed music is. Color is optional and marks something in the data, for example a phrase that comes back, in one Imprint color with a short key that says so; without color no key is needed
- The number of the first measure may stand small above the start of each staff. The note names may stand below the notes for learners, one under each note at the same height on a staff, with the proper signs ♯ and ♭, never `#` or `b`, and with or without the octave
- No axes, ticks or grid besides the staff lines. In interactive libraries hovering a note shows its name, its length, its measure and its beat, and hovering a rest shows its length, measure and beat
- Differs from `piano-roll-midi`, which shows notes as bars over time on a pitch grid, and from `guitar-chord-chart`, which shows finger positions. Chords, several voices, a bass clef, ties, slurs, a pickup measure, dynamics and lyrics are left out on purpose

## What a good version looks like

- A good version shows: a well-known melody that is free of rights, named with its composer or origin, whose pitches and lengths match the tune as people know it.
- A good version shows: staves of five equally spaced lines, each starting with a treble clef whose curl circles the G line and the key signature at its usual places, the time signature stacked on the first staff only, and no axes or ticks.
- A good version shows: every note head at the height its letter and octave give, filled or hollow by its length; single notes with stems up on the right below the middle line and down on the left from it, eighth pairs in one beat joined by a beam in one shared direction, single eighths with a flag.
- A good version shows: ledger lines only as many as a note needs, dots in a space to the right of their heads, accidentals only where a note differs from the key signature, and rests drawn as their own signs.
- A good version shows: thin bar lines between measures whose lengths add up to the time signature, a thin and a thick line at the end, and notes spaced by length so that no head, dot or sign touches a bar line or a neighbor.
- A good version shows: notation in the ink color of the theme, with any color marking something in the data, such as a returning phrase, explained by a short key.
- Expected, not a defect: no axes, ticks or grid, a tune without a rest, an accidental or a ledger line, uneven gaps between notes, stems of beamed notes with different lengths, and a last staff that holds fewer notes than the others.
