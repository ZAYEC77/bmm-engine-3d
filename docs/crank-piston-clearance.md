# Crankshaft / piston clearance (v0.7.1)

The v0.7 CI audit (run 47745482231) reported four crankshaft/piston pairs, each with maximum sampled interference of 306.2426 mm³ at bottom dead centre (cylinders 2/3 at 0°, 1/4 at 180°). Other pairs were not reported at 30° samples.

At BDC the pin axis is 96.25 mm above the crank axis and the nominal skirt reaches 73.25 mm. The estimated cheek envelope extends to approximately 79 mm radius. Introduce two local pin-axis skirt reliefs, beyond ±11.5 mm in X, up to local Z=-15 mm, while preserving full height of central thrust-side skirt sections. No changes to stroke, piston compression height, pin diameter or crankshaft profile. Relief dimensions are estimates, not measured BMM geometry.

Add a targeted exact-solid regression at 15° increments for all four pistons and increase the all-pairs diagnostic audit resolution to 15°. A successful sampled audit is not proof of continuous clearance, nor of OEM geometry. The all-pairs audit remains diagnostic until a clean baseline is verified.
