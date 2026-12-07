# 8XYA test programs (Team C)

8XYA: VX = VX rotated left by (VY AND 7) bits. VF is not modified, because the
variant sheet defines only VX.

## variant_test.ch8 (16 bytes)

| Address | Bytes | Meaning |
|---|---|---|
| 0x200 | 60 81 | V0 = 0x81 (10000001) |
| 0x202 | 61 01 | V1 = 1 |
| 0x204 | 80 1A | V0 = V0 rotated left by (V1 & 7) = 1, giving 0x03 |
| 0x206 | F0 29 | I = font sprite address of digit V0 |
| 0x208 | 62 0A | V2 = 10 (x) |
| 0x20A | 63 0A | V3 = 10 (y) |
| 0x20C | D2 35 | draw 5 rows at (V2, V3) |
| 0x20E | 12 0E | jump to itself (stop) |

## Variants and expected output

| File | Change | Expected digit |
|---|---|---|
| variant_test.ch8 | VY = 1 | 3 |
| variant_test_mask.ch8 | VY = 9 (9 & 7 = 1) | 3 |
| variant_test_zero.ch8 | VY = 0, no rotation | 1 |
| variant_test_vf.ch8 | VF = 0x55 set first, must stay unchanged | 5 |

All four produce the expected digit.