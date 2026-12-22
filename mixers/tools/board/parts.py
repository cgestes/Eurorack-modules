"""Exact parts for machine assembly of B:MIX at JLCPCB: (value, footprint) -> (JLCPCB number, maker's number).

Stock and prices were looked up on 2026-12-22 and change daily. JLCPCB shows what is missing when the BOM is uploaded.
10k, 20k, 68k and 100k are 0.1 % because the audio sums and the gain control need it. One reel per value is
cheaper than a second, looser one.

Three chips are ordered under another name than their value in the schematic, because JLCPCB has more of them or
charges no fee for them: Q704 SI2304DDS is an SI2306BDS, U710 LM2903B an LM2903 and U712 L78M05CDT an L78M05ABDT.
"""
R, C = 'R_0402_1005Metric', 'C_0402_1005Metric'
SOT = 'SOT-23'
JLC = {
    ('100R', R): ('C25076', '0402WGF1000TCE'), ('220R', R): ('C25091', '0402WGF2200TCE'),
    ('1k', R): ('C11702', '0402WGF1001TCE'), ('2k2', R): ('C25879', '0402WGF2201TCE'),
    ('4k7', R): ('C25900', '0402WGF4701TCE'), ('6k8', R): ('C25917', '0402WGF6801TCE'),
    ('56k', R): ('C25796', '0402WGF5602TCE'), ('150k', R): ('C25755', '0402WGF1503TCE'), ('470k', R): ('C25790', '0402WGF4703TCE'),
    ('10k', R): ('C190095', 'RT0402BRD0710KL'), ('20k', R): ('C705630', 'RT0402BRD0720KL'),
    ('68k', R): ('C852889', 'RT0402BRD0768KL'), ('100k', R): ('C852472', 'RT0402BRD07100KL'),
    ('470R', 'R_0603_1608Metric'): ('C23179', '0603WAF4700T5E'),
    ('470R / 0.5W', 'R_1206_3216Metric'): ('C137212', 'RC1206FR-7W470RL'),
    ('22R / 0.5W', 'R_1206_3216Metric'): ('C859157', 'RC1206FR-7W22RL'),
    ('10p C0G', C): ('C32949', 'CL05C100JB5NNNC'), ('22p C0G', C): ('C1555', '0402CG220J500NT'),
    ('68p C0G', C): ('C14441', 'CL05C680JB5NNNC'), ('150p C0G', C): ('C106998', 'CC0402JRNPO9BN151'),
    ('1n2 C0G', C): ('C3010430', 'GRM1555C1H122JA01D'), ('10n', C): ('C15195', 'CL05B103KB5NNNC'),
    ('47n', C): ('C107020', 'CC0402KRX7R8BB473'), ('100n', C): ('C307331', 'CL05B104KB54PNC'),
    ('220n', C): ('C16772', 'CL05B224KO5NNNC'),
    ('1u', 'C_0603_1608Metric'): ('C15849', 'CL10A105KB8NNNC'),
    ('4u7/50V X7R', 'C_1206_3216Metric'): ('C29823', '1206B475K500NT'),
    ('10u/25V', 'C_1210_3225Metric'): ('C700527', 'CC1210KKX7R8BB106'),
    ('47u/25V Elec', 'CP_Elec_6.3x5.4'): ('C970677', 'RVT1E470M0605'),
    ('600R@100MHz', 'L_0805_2012Metric'): ('C1017', 'GZ2012D601TF'),
    ('GREEN', 'LED_0402_1005Metric'): ('C434449', 'SZYY0402YG'), ('RED', 'LED_0402_1005Metric'): ('C130719', 'NCD0402R1'),
    # The green LED must be the yellow-green 2 V kind. A 3 V emerald green would not light fully from +5 V.
    ('BAS70-05', SOT): ('C194653', 'BAS70-05,215'), ('MMBT3904', SOT): ('C20526', 'MMBT3904'),
    ('SI2307CDS', SOT): ('C141561', 'SI2307CDS-T1-GE3'), ('SI2304DDS', SOT): ('C727384', 'SI2306BDS-T1-E3'),
    ('OPA1679', 'TSSOP-14_4.4x5mm_P0.65mm'): ('C2057264', 'OPA1679IPWR'),
    ('TLV9064', 'SOIC-14_3.9x8.7mm_P1.27mm'): ('C388176', 'TLV9064IDR'),
    ('74HC14', 'SOIC-14_3.9x8.7mm_P1.27mm'): ('C5605', '74HC14D,653'),
    ('OPA1688', 'SOIC-8_3.9x4.9mm_P1.27mm'): ('C206212', 'OPA1688IDR'),
    ('LM2903B', 'VSSOP-8_3x3mm_P0.65mm'): ('C110543', 'LM2903DGKR'),
    ('L78M05CDT', 'TO-252-2'): ('C58069', 'L78M05ABDT-TR'),
}
# Not stocked by JLCPCB, so soldered by hand wherever they are.
HAND = {'SSI2164': 'SSI2164S from Sound Semiconductor. The V2164 is not a checked substitute'}
