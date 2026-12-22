"""Dump a KiCad board to JSON (run with KiCad's python, -I).  Usage: dump.py board.kicad_pcb out.json"""
import json
import sys

import pcbnew

MM = 1e-6


def pt(p):
    return [round(p.x * MM, 4), round(p.y * MM, 4)]


def main(src, dst):
    b = pcbnew.LoadBoard(src)
    out = {'file': src, 'layers': {}, 'footprints': [], 'tracks': [], 'vias': [], 'zones': [], 'drawings': []}
    for lid in b.GetEnabledLayers().Seq():
        out['layers'][b.GetLayerName(lid)] = lid
    ds = b.GetDesignSettings()
    out['rules'] = {
        'min_clearance': ds.m_MinClearance * MM, 'min_track': ds.m_TrackMinWidth * MM,
        'min_via': ds.m_ViasMinSize * MM, 'min_through_hole': ds.m_MinThroughDrill * MM,
        'min_annular': ds.m_ViasMinAnnularWidth * MM, 'hole_clearance': ds.m_HoleClearance * MM,
        'hole_to_hole': ds.m_HoleToHoleMin * MM, 'edge_clearance': ds.m_CopperEdgeClearance * MM,
        'min_silk_clearance': ds.m_SilkClearance * MM, 'min_text_height': ds.m_MinSilkTextHeight * MM,
        'min_text_thickness': ds.m_MinSilkTextThickness * MM, 'board_thickness': ds.GetBoardThickness() * MM,
        'copper_layers': ds.GetCopperLayerCount(), 'mask_expansion': ds.m_SolderMaskExpansion * MM,
        'mask_min_width': ds.m_SolderMaskMinWidth * MM,
    }
    bb = b.GetBoardEdgesBoundingBox()
    out['edge_bbox'] = [bb.GetX() * MM, bb.GetY() * MM, bb.GetRight() * MM, bb.GetBottom() * MM]
    for fp in b.GetFootprints():
        f = {
            'ref': fp.GetReference(), 'value': fp.GetValue(), 'fpid': fp.GetFPIDAsString(),
            'layer': b.GetLayerName(fp.GetLayer()), 'pos': pt(fp.GetPosition()),
            'rot': fp.GetOrientationDegrees(), 'attr': fp.GetAttributes(),
            'dnp': fp.IsDNP(), 'excl_bom': bool(fp.GetAttributes() & pcbnew.FP_EXCLUDE_FROM_BOM),
            'excl_pos': bool(fp.GetAttributes() & pcbnew.FP_EXCLUDE_FROM_POS_FILES),
            'board_only': bool(fp.GetAttributes() & pcbnew.FP_BOARD_ONLY),
            'smd': bool(fp.GetAttributes() & pcbnew.FP_SMD), 'tht': bool(fp.GetAttributes() & pcbnew.FP_THROUGH_HOLE),
            'pads': [], 'texts': [], 'fields': {},
        }
        try:
            cy = fp.GetCourtyard(fp.GetLayer())
            if cy.OutlineCount():
                cb = cy.BBox()
                f['courtyard'] = [cb.GetX() * MM, cb.GetY() * MM, cb.GetRight() * MM, cb.GetBottom() * MM]
        except Exception:
            pass
        for fld in fp.GetFields():
            f['fields'][fld.GetName()] = fld.GetText()
            if fld.GetName() in ('Reference', 'Value'):
                f['texts'].append({'kind': fld.GetName(), 'text': fld.GetText(), 'layer': b.GetLayerName(fld.GetLayer()),
                                   'visible': fld.IsVisible(), 'pos': pt(fld.GetPosition()),
                                   'h': fld.GetTextHeight() * MM, 'w': fld.GetTextWidth() * MM,
                                   'thick': fld.GetTextThickness() * MM,
                                   'angle': fld.GetTextAngleDegrees(), 'draw_angle': fld.GetDrawRotation().AsDegrees(),
                                   'mirrored': fld.IsMirrored()})
        for it in fp.GraphicalItems():
            if it.GetClass() == 'PCB_TEXT':
                f['texts'].append({'kind': 'text', 'text': it.GetText(), 'shown': it.GetShownText(True),
                                   'layer': b.GetLayerName(it.GetLayer()),
                                   'visible': it.IsVisible(), 'pos': pt(it.GetPosition()), 'h': it.GetTextHeight() * MM,
                                   'w': it.GetTextWidth() * MM, 'thick': it.GetTextThickness() * MM,
                                   'angle': it.GetTextAngleDegrees(), 'draw_angle': it.GetDrawRotation().AsDegrees(),
                                   'mirrored': it.IsMirrored()})
        for pad in fp.Pads():
            layers = [b.GetLayerName(l) for l in pad.GetLayerSet().Seq()]
            d = {
                'num': pad.GetNumber(), 'net': pad.GetNetname(), 'pos': pt(pad.GetPosition()),
                'size': [pad.GetSizeX() * MM, pad.GetSizeY() * MM], 'shape': pad.GetShape(pcbnew.F_Cu),
                'attr': pad.GetAttribute(), 'drill': [pad.GetDrillSizeX() * MM, pad.GetDrillSizeY() * MM],
                'drill_shape': pad.GetDrillShape(), 'rot': pad.GetOrientationDegrees(), 'layers': layers,
                'pinfunc': pad.GetPinFunction(), 'pintype': pad.GetPinType(),
            }
            bbp = pad.GetBoundingBox()
            d['bbox'] = [bbp.GetX() * MM, bbp.GetY() * MM, bbp.GetRight() * MM, bbp.GetBottom() * MM]
            f['pads'].append(d)
        out['footprints'].append(f)
    for t in b.GetTracks():
        cls = t.GetClass()
        if cls == 'PCB_VIA':
            out['vias'].append({'net': t.GetNetname(), 'pos': pt(t.GetPosition()), 'drill': t.GetDrillValue() * MM,
                                'dia': t.GetWidth(pcbnew.F_Cu) * MM, 'top': b.GetLayerName(t.TopLayer()),
                                'bot': b.GetLayerName(t.BottomLayer()), 'type': t.GetViaType()})
        else:
            d = {'net': t.GetNetname(), 'layer': b.GetLayerName(t.GetLayer()), 'w': t.GetWidth() * MM,
                 'a': pt(t.GetStart()), 'b': pt(t.GetEnd()), 'len': t.GetLength() * MM, 'cls': cls}
            if cls == 'PCB_ARC':
                d['mid'] = pt(t.GetMid())
            out['tracks'].append(d)
    for z in b.Zones():
        zd = {'net': z.GetNetname(), 'name': z.GetZoneName(), 'layers': [b.GetLayerName(l) for l in z.GetLayerSet().Seq()],
              'prio': z.GetAssignedPriority(), 'rule_area': z.GetIsRuleArea(), 'clearance': z.GetLocalClearance() * MM if z.GetLocalClearance() is not None else None,
              'min_thick': z.GetMinThickness() * MM, 'pad_conn': z.GetPadConnection(),
              'thermal_gap': z.GetThermalReliefGap() * MM, 'thermal_spoke': z.GetThermalReliefSpokeWidth() * MM,
              'island_mode': z.GetIslandRemovalMode(), 'filled': {}, 'outline': []}
        ol = z.Outline()
        for i in range(ol.OutlineCount()):
            o = ol.Outline(i)
            zd['outline'].append([pt(o.CPoint(k)) for k in range(o.PointCount())])
        for l in z.GetLayerSet().Seq():
            try:
                fp_ = z.GetFilledPolysList(l)
                polys = []
                for i in range(fp_.OutlineCount()):
                    o = fp_.Outline(i)
                    holes = []
                    for h in range(fp_.HoleCount(i)):
                        ho = fp_.Hole(i, h)
                        holes.append([pt(ho.CPoint(k)) for k in range(ho.PointCount())])
                    polys.append({'outer': [pt(o.CPoint(k)) for k in range(o.PointCount())], 'holes': holes})
                zd['filled'][b.GetLayerName(l)] = {'area_mm2': fp_.Area() * MM * MM, 'polys': polys}
            except Exception as e:  # noqa
                zd['filled'][b.GetLayerName(l)] = {'error': str(e)}
        out['zones'].append(zd)
    for d in b.GetDrawings():
        dd = {'cls': d.GetClass(), 'layer': b.GetLayerName(d.GetLayer())}
        if d.GetClass() == 'PCB_SHAPE':
            dd.update({'shape': d.GetShape(), 'a': pt(d.GetStart()), 'b': pt(d.GetEnd()), 'w': d.GetWidth() * MM})
            if d.GetShape() == pcbnew.SHAPE_T_ARC:
                dd['c'] = pt(d.GetCenter())
            if d.GetShape() == pcbnew.SHAPE_T_CIRCLE:
                dd['c'] = pt(d.GetCenter())
                dd['r'] = d.GetRadius() * MM
            if d.GetShape() == pcbnew.SHAPE_T_POLY:
                ps = d.GetPolyShape()
                dd['poly'] = [[pt(ps.Outline(i).CPoint(k)) for k in range(ps.Outline(i).PointCount())] for i in range(ps.OutlineCount())]
        elif d.GetClass() == 'PCB_TEXT':
            dd.update({'text': d.GetText(), 'pos': pt(d.GetPosition()), 'h': d.GetTextHeight() * MM,
                       'thick': d.GetTextThickness() * MM, 'angle': d.GetTextAngleDegrees(), 'mirrored': d.IsMirrored()})
        out['drawings'].append(dd)
    # stackup
    try:
        st = ds.GetStackupDescriptor()
        out['stackup'] = []
        for it in st.GetList():
            out['stackup'].append({'type': it.GetTypeName(), 'layer': it.GetLayerName(), 'thick': it.GetThickness() * MM,
                                   'mat': it.GetMaterial(), 'epsr': it.GetEpsilonR()})
    except Exception as e:  # noqa
        out['stackup_error'] = str(e)
    json.dump(out, open(dst, 'w'))
    print(src, len(out['footprints']), 'fps', len(out['tracks']), 'tracks', len(out['vias']), 'vias', len(out['zones']), 'zones')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
