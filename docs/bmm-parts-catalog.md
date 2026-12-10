# BMM engineering parts catalog

The machine-readable [catalog](../specs/bmm-parts.json) is a working engineering inventory for the EA188 2.0 TDI PD BMM in the Octavia II reference installation. It is separate from the generated physical assembly BOM: 245 inventory rows are not 245 individual solids or OEM orderable parts.

| Group | Rows |
| --- | ---: |
| Block and cranktrain | 33 |
| Head and valve gear | 26 |
| PD injection and tandem pump | 26 |
| Timing | 21 |
| Lubrication | 32 |
| Air and exhaust | 30 |
| Cooling | 11 |
| Accessories | 24 |
| Vehicle systems | 42 |
| Total | 245 |

Baseline: 83 represented, 12 partial, 150 unmapped; 91 distinct mesh keys. A shared mesh key can map to multiple inventory rows (e.g. intake/exhaust valves or the combined exhaust manifold/turbine casting). Do not sum these mappings to obtain physical instance counts. The existing 163-body assembly is unchanged.

## Data contract

- Stable internal `id`, functional `group`, `scope` (core, attached, vehicle), English `name`, nominal `quantity` (null if unresolved), optional `quantity_note`.
- `mesh_keys` identify shape types exported by models/build.py into viewer/geometry.json; they are not GLB node names. For example piston maps to piston_1 through piston_4 in the assembly, whereas valve maps to both valve_intake_N and valve_exhaust_N. Individual node binding is a future enhancement.
- `represented`: a named schematic geometry exists. `partial`: shared or incomplete geometry. `unmapped`: no explicit mapping; inspect integrated geometry before creating new solids.
- The source list is a research starting point, not per-row verification. No OEM part numbers or VIN-specific compatibility claims. Nominal quantities and candidate internal supplier parts require further verification, including equipment-dependent items. Do not confuse integral machining features with separately installed parts.

## Validation and next steps

Maintain all existing geometry, kinematics, collision and export gates. A catalog test checks schema invariants and compares mesh keys with the existing build color registry (the registry is used for every exported shape). The current change does not run the CAD generator or alter the viewer.

Prioritize missing timing covers, complete water pump and cooling circuit, cam bearing caps and valve retainers, injector mounting/seals, separate EGR cooler and valve, oil cooler and sensors, crank sealing flanges and flywheel. Verify each against the BMM-specific workshop illustrations and an applicable OEM EPC before geometry work. Catalog expansion and geometry work are separate increments; this does not authorize v0.14 or alter the existing roadmap.

For a truly exhaustive OEM list, establish VIN/production date and equipment, enumerate applicable EPC diagrams and fastener variants, and record per-row evidence, OEM numbers and exact quantities. Supplier-internal parts may require separate technical documentation. This initial engineering inventory does not claim that level of completeness.
