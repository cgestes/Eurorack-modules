# Blanks production

Run `python3 tools/gerbers.py blanks` from the repository root. Use the [illustrated list](../README.md) to choose one of the 19 reversible designs. Each [faceplate](faceplates/) has three finishes. Select one job per design and upload only its local ZIP. Each contains both faces and the drills.

| Folder | Intended use |
|---|---|
| `hatch/` | JLCPCB gold hatch |
| `relief/` | JLCPCB black relief |
| `original/` | Original Rev A artwork |

The [JLCPCB coupon](coupons/finish-coupon/hatch/) and [original coupon](coupons/finish-coupon/original/) are separate test jobs. The optional [strips-1hp-set](sets/strips-1hp-set/) puts Arc, Chain and Pulse on one original carrier. Check the [ordering notes](../jlcpcb/README.md) and the [1 HP frame instructions](../README.md#three-strips-on-one-frame).
