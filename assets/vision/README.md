# Clash price digits

`clash_digits.png` contains normalized, cropped price glyphs used by the affordability reader. The atlas has columns for digits 0 through 9. Each 40 × 40 tile is one example, and empty tiles are ignored. `clash_digits.json` records the tile size, counts, and identifiers of the source fixtures.

The reader finds glyph boundaries and compares each digit shape with the atlas. It can reject clipped, ambiguous, and nonnumeric shapes. The purchase flow also checks the independent game confirmation and the current resource budget before spending. The packaged self-test checks that every digit class is present.
