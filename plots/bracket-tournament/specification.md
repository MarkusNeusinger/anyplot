# bracket-tournament: Knockout Tournament Bracket with Scores and the Champion's Path

## Description

A tournament bracket shows a knockout competition from the first round to the final. Every match is a pair of slots with names and scores, and right-angled lines lead each winner to the next match until one champion is left. Sports media, clubs, schools and e-sports organizers use it, because it shows at a glance who met whom, how each match ended and which way the champion took.

## Applications

- Publishing the results of a cup or a play-off in a sports report
- Showing the course of an e-sports or chess event to its audience
- Announcing the results of a school contest in debating, spelling or robotics
- Letting an audience choose a favorite, such as a soup or a mascot, in a series of votes between two candidates

## Data

- `round` (integer) - 1 for the first round, counted up to the final, for example 2
- `match` (integer) - position of the match in its round, counted from the top, for example 1
- `team_a` (string) - the opponent in the upper slot, for example Mossbridge
- `team_b` (string) - the opponent in the lower slot, for example Paper Foxes
- `score_a` (integer) - the score of the upper opponent, for example 3
- `score_b` (integer) - the score of the lower opponent, for example 1
- `winner` (string) - the opponent that advances, for example Mossbridge
- `tiebreak` (string, optional) - how a level match was decided, for example 3–4 on penalties, upper opponent first, where the lower opponent won; empty when the scores differ
- `seed_a` (integer, optional) - ranking of the upper opponent before the tournament, for example 1
- `seed_b` (integer, optional) - ranking of the lower opponent before the tournament, for example 8
- Size: 8 or 16 teams, which gives 7 or 15 rows, one per match
- Example: an invented knockout contest of 8 or 16 seeded opponents in any field, be it a sport, a game, a test of skill or a vote, with scores in the unit of that contest, where the higher one wins, and at least one level match with its decision; either size is correct. No team, person, company or program carries the name of a well-known real one in that field; kinds of thing that a vote compares, such as birds or dishes, keep their real names

## Notes

- Each match is two slots of equal size, one directly above the other and touching or separated by a thin rule. Names are aligned on one side of the slot and scores on the other, and neither is cut off; all slots in the bracket have the same width, wide enough for the longest name
- Where the data has seeds, each slot shows its seed as a small number before the name; where it has none, no seed is shown
- The winner of a match appears in the next round: matches 1 and 2 feed match 1, matches 3 and 4 feed match 2, and so on, and the winner of the odd-numbered match takes the upper slot
- Every match is centered vertically between the two matches that feed it. The connecting line is right-angled: it leaves the outer edge of a match at the height where its two slots meet, runs horizontally, turns vertically, and ends at the facing edge of the slot its winner fills, at that slot's vertical middle, without a gap
- The rounds run from left to right, or from both sides to a final in the center; both forms are correct. In the two-sided form the first half of each round's matches stands on the left and the second half on the right, each counted from the top, and the two semifinal winners meet in the final between them
- Every round has its name above its column, such as Round of 16, Quarterfinals, Semifinals and Final, with clear space between these names and the title block, so that they do not read as one more line of the subtitle. The title or a subtitle says what the contest is and what the scores count, for example goals or votes
- The higher score belongs to the team that advances. A level score shows how the match was decided right beside it, inside its match or directly next to it, without crowding another match or reading as a caption of that one. The note agrees with the winner. Where it gives two numbers, they stand in the order of the slots, the upper opponent first, for example a small "3–4 pen." or "jury 2–3" where the lower opponent won. The winner's number first is just as good where the words make that clear, for example "won re-vote 54–46" or "faster run 1:41 vs. 1:47", or where the note stands in the winner's row, inside the slot or beside it
- In each match the winner is in strong text, for example bold in the main ink color, and the loser in muted but readable text, for example in the muted ink at normal weight
- The champion's path is highlighted without a gap from its first slot to a champion's box after the final, or above or below the final in the two-sided form; the box names the champion. The highlight is the border or fill of the champion's slot in every match and the connecting lines between these slots, drawn in the first Imprint color (brand green), and no line crosses a name. All other lines and slot borders use a neutral or muted ink. This is the only use of the highlight color, and wins and losses are not marked in green and red
- If the number of teams is not 8 or 16, a team without a first opponent enters in round 2. The number of the match it did not play stays unused, and no empty match is drawn
- No axes, ticks or grid. A match for third place and a second bracket for losers are not part of this plot type
- Compute the layout (the column of each round and the vertical position of each match) from `round` and `match`; never place matches by hand-typed coordinates
- Check values: every match eliminates one team, so there is always one match fewer than teams. 16 teams play 8 + 4 + 2 + 1 = 15 matches, and the champion wins 4 of them; 8 teams play 7 matches, and the champion wins 3. With seeds, the two seeds of every first match add up to 9 with 8 teams and to 17 with 16, and seeds 1 and 2 stand in different halves, so that they can meet only in the final, for example 1–8, 4–5, 3–6 and 2–7 ([source](https://en.wikipedia.org/wiki/Single-elimination_tournament)). Where the scores are votes and the picture names the number of voters or judges, the two scores of every match, and the two numbers of a repeated vote, add up to it
- Differs from the existing `dendrogram-basic` spec, where the height of a bracket is a merge distance, and from `network-hierarchical`, which has no pairs, scores or winners
- Reference: https://en.wikipedia.org/wiki/Bracket_(tournament)

## What a good version looks like

- A good version shows: every match as two equal slots, one above the other, with the name on one side and the score on the other, each match centered between the two matches that feed it and each round named above its column.
- A good version shows: right-angled connecting lines that leave each match where its two slots meet and end at the edge of the slot its winner fills, so every winner can be followed into the next round.
- A good version shows: the winner of every match in strong text and the loser in muted but readable text, with the higher score on the winner and, beside every level score, a note that agrees with the winner.
- A good version shows: the champion's path in one highlight color, through the champion's slot in every match and the lines between them without a gap, to a box that names the champion, while all other lines stay neutral.
- Expected, not a defect: empty space above, below and between the matches that grows toward the final, and a final column or center with a single match.
- A good version shows: where names are long, every slot is wide enough for the full name and its score, and no connecting line crosses a name.
