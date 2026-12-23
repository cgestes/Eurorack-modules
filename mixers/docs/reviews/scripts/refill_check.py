"""Do the zone fills stored in a board file equal a fresh refill? (run with KiCad's python, -I)
Usage: refill_check.py board.kicad_pcb [out.kicad_pcb]   - writes the refilled copy when a second path is given."""
import sys
import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
MM2 = 1e-12


def areas():
    out = {}
    for i, z in enumerate(b.Zones()):
        if z.GetIsRuleArea():
            continue
        for l in z.GetLayerSet().Seq():
            p = z.GetFilledPolysList(l)
            out[(i, z.GetNetname(), b.GetLayerName(l))] = (p.Area() * MM2, p.OutlineCount())
    return out


before = areas()
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
after = areas()
worst = 0.0
for k in sorted(before):
    d = after[k][0] - before[k][0]
    worst = max(worst, abs(d))
    flag = '' if abs(d) < 0.01 and before[k][1] == after[k][1] else '   <-- differs'
    print('  zone %-2d %-6s %-7s stored %9.3f mm2 (%d islands)  refilled %9.3f mm2 (%d islands)  diff %+.4f%s' % (k[0], k[1], k[2], before[k][0], before[k][1], after[k][0], after[k][1], d, flag))
print(sys.argv[1].split('/')[-1], 'largest area change after refill: %.4f mm2' % worst)
if len(sys.argv) > 2:
    b.Save(sys.argv[2])
