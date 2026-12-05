# Better code counts as an improvement, even when the picture stays the same

- Date: 2026-12-04
- Proposed: a block of the Python regeneration run was judged by picture alone, and a third of its sample showed the same picture with code that now follows the adaptable-code convention, so the share of better pairs missed its line by construction. Three ways were on the table: accept the block and count such pairs as better from the next block on, count only pairs whose form check passed, or stop the next block. Later in the day the gate was found to keep such pairs too, whenever their renders differed by more than the identity bound.
- Decided: accept the block and count a pair as better when its picture is the same and its code is measurably better. His reason: everything should be right, the spec, the code and the picture, example and design, because users pick a plot by its picture and then want to use its code. Asked how to bring the gate in line while the next block ran, he chose to start that block at once with the gate as it was, merge the gate change after it, and give the pairs the gate kept for no visible improvement a block of their own.
- Where: #18265
