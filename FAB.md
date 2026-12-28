# Fabrication log

## 24 December 2026

**Sent to fab** · Five sets of three Doseur modules and five sets of five Toil modules, for 40 modules in total. Delivery, fit checks and bench tests are still pending.

### Component purchases

Open [Parts in Rackapp](rack/parts.html) to update the shopping list. The [repository plan](hardware/parts/plan.json) starts with these 40 modules. As of 28 December 2026 the owner confirmed **no loose parts ordered**. Stock starts at zero until counted.

The [printable checklist](output/pdf/Doseur-Toil-shopping-list.pdf) and [workbook](outputs/doseur-toil-20261225/Doseur-Toil-shopping-list.xlsx) are snapshots from 25 December. The batch needs 595 mixer hand-fit parts and 3,135 Toil board parts, assuming the full planned mixer PCBA and bare Toil boards. Add 15 Gargler sockets and 50 cables for five independent systems. Check knobs, fixings and optional parts separately.

### Toil

All five modules use the Thonk control boards and Rev J1 front panels. ChordSeq was left out of the order. Each link opens the panel Gerbers in the module’s own repository.

| Module | Front panel |
|---|---|
| Gargler | [Rev J1](https://github.com/cgestes/GARGLER/blob/cc6701251257ad8d60ecf9358c6020f7c005504a/JLCPCB_UPLOAD/UPLOAD-GARGLER-RevJ1.zip) |
| Clonk | [Rev J1](https://github.com/cgestes/CLONK/blob/0c5384a283b0085635d96250e6de325e2f0803c7/JLCPCB_UPLOAD/UPLOAD-CLONK-RevJ1.zip) |
| Wavefolder | [Rev J1](https://github.com/cgestes/EurorackWaveFolder/blob/68fb4062a0d521e063d089aaad802fc5979ca5d8/JLCPCB_UPLOAD/UPLOAD-WAVEFOLDER-RevJ1.zip) |
| Wavefreaker | [Rev J1](https://github.com/cgestes/EurorackWaveFreaker/blob/7a0da2e3a742e8c235bc596fd70a12364d38ecdc/JLCPCB_UPLOAD/UPLOAD-WAVEFREAKER-RevJ1.zip) |
| RAT | [Rev J1](https://github.com/cgestes/RAT/blob/0b6a7f2b98da0f27553e3c8f7c6a9ce87801e53d/JLCPCB_UPLOAD/UPLOAD-RAT-RevJ1.zip) |

### Doseur mixers

See [F2026-0001](mixers/production/history/2026/F2026-0001/events.md) for the upload history. Confirm the final assembled quantities against JLCPCB’s report.

[Release `8598117`](https://github.com/cgestes/Eurorack-modules/tree/859811754f22557dc6ab5caaa61b0bc5f06e2b7923946fd1b0126b71dc64b0fb/mixers) includes the [six-board electronics order](https://github.com/cgestes/Eurorack-modules/tree/859811754f22557dc6ab5caaa61b0bc5f06e2b7923946fd1b0126b71dc64b0fb/mixers/Set/Order) and three separate front panels.

| Module | Face | Engine | Front panel |
|---|---|---|---|
| [Doseur](mixers/modules/doseur/README.md) | P5.1 | P5 | P5.1 |
| [Doseur Send](mixers/modules/doseur-send/README.md) | P2 | P2 | P2 |
| [Doseur CV](mixers/modules/doseur-cv/README.md) | P2 | P2 | P2 |

When the boards arrive, match the **DOSEUR P5.1** Face to the front with the headphone jack at the far right.
