# Doseur A2 · 12 × 12 stereo routing study

This independent ngspice model tests the rear links for two rows of Doseur and four Doseur Send modules per row. The main L/R mix is separate from the 12 stereo sends. Fitting a Doseur CV on each row uses 74 HP per row. Each VCA and balance setting acts on the local channel before the modelled links. This test begins at the post-control stereo signals. The Doseur CV circuits are unchanged from system study 01.

## Topology

The two Doseur modules receive inputs 1–6 and 7–12. Within each row, each Doseur Send buffers all six local stereo pairs and passes them eastward. The first bank receives them from the mixer. Every other bank receives its predecessor’s buffered output. A bank uses three dual-gang controls per input. The A/B/C markings refer to local columns. The global bank labels are A–C, D–F, G–I and J–L in rack order.

Every main or send output side adds six local contributions with a gain of 1/8, using 80 kΩ inputs, 10 kΩ feedback, and a unity inverter. The lower device also adds its corresponding upper sum at unity. No upper main signal is included in the lower row’s individual channel feeds. Top outputs therefore carry partial sums and bottom outputs carry complete sums. Each Doseur has a headphone level control and a fixed-gain main output.

## Reproduce the checks

From this directory, run `python3 grid.py` with ngspice on the executable search path. The Python script writes four netlists and the raw text and CSV results. No Python dependencies are required. The four .cir files also run separately via ngspice in batch mode. Use a fresh directory to preserve the originals.

Each pattern exercises left and right independently with one unit source active out of 24, then with all 24 sources at 5 V simultaneously. The 52 outputs are two rows × 13 stereo buses × two sides. There are 1,300 comparisons per pattern, 5,200 overall. Each output must agree with direct arithmetic to within 0.1 mV. Each CSV has the stimulus name followed by voltages at out1... for the upper outputs and out2... for the lower outputs. Peak represents the coherent input test.

- pattern uses 144 distinct, nonzero gain settings listed in stereo-gains.csv. Left and right have the same gain at each intersection.
- identity connects inputs 1–12 to sends A–L one to one.
- silent turns off all sends and preserves the main mix.
- unity sets all 144 sends fully open. Each lower bus and main side reaches 7.5 V under the simultaneous test.

This is a DC transfer model after the AC input stage with ideal link drivers, ideal gain elements and high-gain unsaturated amplifiers. It checks topology, polarity and gain. Physical output swing, plug and cable loading, crosstalk, grounding, noise, power consumption, heat and stability through the fourth bank need hardware verification. The results are not a specification for real modules.
