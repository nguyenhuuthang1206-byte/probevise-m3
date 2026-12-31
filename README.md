# ProbeVise-M3: board vise with probe holder

A 3D printed vise that holds a circuit board flat while you solder or measure, with an arm that keeps an oscilloscope probe in place.

![ProbeVise-M3 rev 1.1 holding a board, rendered from the CAD files](docs/img/cover.jpg)

*Rendered from the CAD files.*

> **Status:** Rev 1.1 is a checked CAD design. No unit has been printed yet, and clamping force has not been measured. Do not print rev 1.0; it cannot be assembled.

Project page with a 3D view: https://nguyenhuuthang1206-byte.github.io/probevise-m3/

## Specification

- Board width: 10 to 100 mm between the jaws
- Board thickness: up to 2.0 mm
- Board length: no limit, the grooves are open at both ends
- Probe diameter: about 9 to 10.5 mm
- Base: 180 x 132 x 14 mm
- Printed volume: 649 cm3 in seven parts, solid

## Hardware to buy

| Qty | Item | Use |
|---|---|---|
| 2 | Steel rod, 8 mm diameter, 160 mm long | Guide rails |
| 1 | M8 threaded rod, 190 mm | Leadscrew |
| 2 | M8 nut, 13 mm across flats | Sliding jaw and handwheel |
| 3 | M8 thin nut, 4 mm high | Two for the clamping collar, one to lock the handwheel |
| 2 | M8 washer, 16 mm outside, 1.6 mm thick | Thrust faces of the right block |
| 4 | M4 x 8 mm heat-set insert, 5.6 mm hole | End blocks |
| 1 | M4 x 8 mm heat-set insert, 5.6 mm hole | Probe arm |
| 6 | M3 x 5.5 mm heat-set insert, 4.0 mm hole | Rail locks and probe tower |
| 4 | M4 x 16 mm cap screw | End blocks, from below |
| 2 | M3 x 16 mm cap screw | Probe tower, from below |
| 4 | M3 x 10 mm set screw | Rail locks |
| 1 | M4 x 25 mm cap screw | Probe arm pivot |
| 1 | M3 x 25 mm cap screw and nut | Probe pinch |
| 4 | Magnet, 10 x 3 mm | Optional, for steel benches |

## Assembly

1. Press the heat-set inserts into the undersides and sides of both end blocks, the underside of the probe tower and the back of the probe arm.
2. Screw the left block to the base from below. Push both rails in and lock them with set screws.
3. Push an M8 nut up into the slot under the sliding jaw. Slide the jaw onto the rails.
4. Lock two thin nuts against each other 40 mm from one end of the rod and put a washer on the side facing that end. Thread the other end through the jaw nut into the left block.
5. Slide the right block over the rails and the rod so the collar sits in its recess. Screw it to the base and lock the rails.
6. Add the outer washer, the handwheel, its nut and the thin lock nut. Leave just enough play for the wheel to turn.
7. Screw the tower to the base from below and fit the probe arm.

Print the parts in PETG or ABS. PLA softens near a soldering iron.

## What was checked

- No interference between the seven printed parts and the fasteners.
- The jaw was moved through its full travel in nine steps without touching anything.
- A straight tool path reaches every screw head.
- Both captive nuts fit through their slots.
- All results are in `mechanical/fit_report.json`, written by the same script that builds the parts.

## Changes from rev 1.0

- The end blocks and the tower are now screwed on from below. In rev 1.0 there was no way to reach the screw heads.
- The jaw nut and the handwheel nut can now be inserted. In rev 1.0 both pockets were closed.
- A collar takes the clamping force. In rev 1.0 nothing stopped the leadscrew from moving out when the jaw was tightened.
- The rail lock screws now reach the rails.
- The tower stands outside the jaw travel. In rev 1.0 the jaw hit it with boards narrower than about 77 mm.
- The clamping range is stated as 10 to 100 mm. The 115 mm of rev 1.0 was not reachable.
- The grooves run the full jaw width, so long boards can stick out on both sides.
- The base is 132 mm deep instead of 110 mm.

![Exploded view](docs/img/exploded.jpg)

## Printed parts

| Part | Size (mm) | Volume (cm3) |
|---|---|---|
| 01_Base_Frame | 180.0 x 132.0 x 14.0 | 293.2 |
| 02_End_Block_Left | 24.0 x 92.0 x 56.0 | 116.3 |
| 03_End_Block_Right | 22.0 x 92.0 x 42.0 | 78.7 |
| 04_Sliding_Jaw | 24.0 x 92.0 x 55.5 | 110.2 |
| 05_Knurled_Handwheel | 22.0 x 37.6 x 37.6 | 20.7 |
| 06_Probe_Clamp_Tower | 22.0 x 16.0 x 72.0 | 21.0 |
| 07_Probe_Holder_Jaw | 18.0 x 42.5 x 14.0 | 8.9 |

STEP files are in `mechanical/step`, STL files in `mechanical/stl`. To rebuild them, run `freecadcmd mechanical/build_probevise.py` with FreeCAD 1.1.

## License

CERN-OHL-S v2.
