"""Locked 1k jack-series part; power bounds cover sustained ground shorts only."""

MPN = '1206W4F1001T5E'
LCSC = 'C4410'
FOOTPRINT = 'Resistor_SMD:R_1206_3216Metric'
RATING_W = .25
RAIL_ENVELOPE_V = 12.6
TOLERANCE = .01
# Uni-Royal SMD-SP-001 V.9, section 8: full power through 70 C,
# linear derating to zero at 155 C. 85 C is a review envelope, not a
# measured enclosure temperature; prototype qualification is still required.
REVIEW_AMBIENT_C = 85.


def available_power(ambient_c):
    return RATING_W * max(0., min(1., (155. - ambient_c) / 85.))


def apply(parts, output_nets):
    for part in parts.values():
        nets = set(part['pins'].values())
        if part.get('kind') == 'R' and part['value'] == '1k' and 'GND' not in nets and nets & output_nets:
            part.update(footprint=FOOTPRINT, power_rating_w=RATING_W,
                        manufacturer_part_number=MPN)
