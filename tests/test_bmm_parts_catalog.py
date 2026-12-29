"""Catalog integrity checks without loading CadQuery or generating geometry."""
import ast
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_catalog_integrity():
    catalog = json.loads((ROOT / "specs/bmm-parts.json").read_text())
    assert catalog["schema_version"] == 3
    parts = catalog["parts"]
    ids = [p["id"] for p in parts]
    assert len(ids) == len(set(ids)) == 520
    for p in parts:
        assert p["id"].startswith(p["group"] + ".")
        assert p["scope"] in {"core", "attached", "vehicle"}
        assert p["name"].strip()
        assert p["quantity"] is None or (
            type(p["quantity"]) is int and p["quantity"] > 0
        )
        assert p["status"] in {"represented", "partial"}
        assert p["mesh_keys"], p["id"]
        assert len(p["mesh_keys"]) == len(set(p["mesh_keys"]))


def test_catalog_covers_export_color_registry():
    # build() indexes colors[k] for every physical assembly shape.
    # Parse its static registry rather than importing the CAD stack.
    tree = ast.parse((ROOT / "models/build.py").read_text())
    build = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "build")
    keys = set()
    for node in ast.walk(build):
        if isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "colors" for t in node.targets
        ) and isinstance(node.value, ast.Dict):
            keys.update(ast.literal_eval(k) for k in node.value.keys)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if isinstance(node.func.value, ast.Name) and node.func.value.id == "colors" and node.func.attr == "update":
                assert all(k.arg is not None for k in node.keywords)
                keys.update(k.arg for k in node.keywords)
    # The three ring keys are generated in build() rather than literal entries.
    keys.update(f"piston_ring_{i}" for i in range(1, 4))
    catalog = json.loads((ROOT / "specs/bmm-parts.json").read_text())
    mapped = {k for p in catalog["parts"] for k in p["mesh_keys"]}
    # The separate drivetrain registry is checked against all of its
    # generated solids in test_drivetrain. Keep this test CadQuery-free.
    drive_nodes = {n['id'] for n in catalog['nodes'] if n['parent_id'] in {'assembly.gearbox', 'group.chassis'}}
    drive = {k for p in catalog['parts'] if p['parent_id'] in drive_nodes
             for k in p['mesh_keys'] if not k.startswith('q02_')}
    assert len(drive) == 278 and not keys.intersection(drive)
    keys.update(drive)
    assert mapped == keys, {"unknown": sorted(mapped - keys), "unmapped": sorted(keys - mapped)}


def test_catalog_evidence_and_oem_references():
    catalog = json.loads((ROOT / "specs/bmm-parts.json").read_text())
    source_ids = [s["id"] for s in catalog["sources"]]
    assert len(source_ids) == len(set(source_ids))
    for p in catalog["parts"]:
        for e in p.get("evidence", []):
            assert e["source_id"] in source_ids
            assert e["locator"].strip()
            assert e["claim"] in {"component_presence", "oem_cross_reference"}
        for ref in p.get("oem_references", []):
            assert ref["source_id"] in source_ids
            assert ref["locator"].strip()
            assert re.fullmatch(r"[A-Z0-9]+", ref["number"])
            assert type(ref["quantity"]) is int and ref["quantity"] > 0
            assert ref["confidence"] in {"candidate", "engine_code_match"}
            assert ref["scope"] in {"component", "assembly_containing_component"}


def test_bmm_dual_valve_springs():
    parts = {p["id"]: p for p in json.loads(
        (ROOT / "specs/bmm-parts.json").read_text())["parts"]}
    outer, inner = parts["head.012"], parts["head.027"]
    assert outer["quantity"] == inner["quantity"] == 8
    assert outer["status"] == "represented"
    assert outer["mesh_keys"] == ["valve_spring"]
    assert inner["status"] == "represented"
    assert inner["mesh_keys"] == ["valve_spring_inner"]


def test_bmm_pd_seals_and_ball_pin():
    parts = {p["id"]: p for p in json.loads(
        (ROOT / "specs/bmm-parts.json").read_text())["parts"]}
    for part_id in ("pd.010", "pd.027", "pd.028", "pd.029", "pd.030", "pd.031"):
        p = parts[part_id]
        assert p["quantity"] == 4
        assert p["status"] in ("represented", "partial")
        assert p["mesh_keys"]
        assert any(e["source_id"] == "bmm_pd_service" for e in p["evidence"])
    assert parts["pd.018"]["status"] == "partial"
    assert parts["pd.018"]["mesh_keys"] == ["tandem_pump_housing"]
    assert parts["pd.024"]["quantity"] is None
    for part_id in ("pd.032", "pd.033"):
        assert parts[part_id]["quantity"] is None


def test_bmm_timing_catalog_reference():
    catalog = json.loads((ROOT / "specs/bmm-parts.json").read_text())
    parts = {p["id"]: p for p in catalog["parts"]}
    source_ids = {s["id"] for s in catalog["sources"]}
    belt = parts["timing.006"]
    dims = belt["reference_dimensions"]
    assert dims["teeth"] == 120 and dims["width_mm"] == 30
    assert abs(dims["teeth"] * dims["pitch_mm"] - dims["pitch_length_mm"]) < 1e-8
    assert set(dims["source_ids"]) <= source_ids
    assert belt["status"] == "represented"
    drive = json.loads((ROOT / "specs/bmm.json").read_text())["timing_drive_model"]
    assert (drive["belt_teeth"], drive["belt_width"], drive["pitch"]) == (
        dims["teeth"], dims["width_mm"], dims["pitch_mm"])
    assert belt["mesh_keys"] == ["timing_belt"]
    for part_id in ("timing.012", "timing.013", "timing.014", "timing.015",
                    "timing.022", "timing.023", "timing.024"):
        p = parts[part_id]
        assert p["quantity"] == 1
        assert p["mesh_keys"] and p["status"] != "unmapped"
        assert any(e["source_id"] == "bmm_timing_service" for e in p["evidence"])


def test_cranktrain_piston_variants_and_supplier_evidence():
    catalog = json.loads((ROOT / "specs/bmm-parts.json").read_text())
    parts = {p["id"]: p for p in catalog["parts"]}
    sources = {s["id"] for s in catalog["sources"]}
    for p in parts.values():
        for ref in p.get("supplier_references", []):
            assert ref["source_id"] in sources
            assert ref["manufacturer"].strip()
            assert re.fullmatch(r"[A-Z0-9]+", ref["number"])
            assert ref["quantity"] is None or (
                type(ref["quantity"]) is int and ref["quantity"] > 0
            )
            assert ref["confidence"] in {"candidate", "engine_code_match"}
            assert ref["locator"].strip()
        if "reference_dimensions" in p:
            assert set(p["reference_dimensions"]["source_ids"]) <= sources
            assert p["reference_dimensions"]["source_ids"]
    variants = [parts["block.006"], parts["block.034"]]
    assert sum(p["quantity"] for p in variants) == 4
    for p, number in zip(variants, ("0280600", "0280700")):
        assert p["quantity"] == 2
        assert p["status"] == "represented"
        assert p["mesh_keys"] == ["piston" if number == "0280600" else "piston_34"]
        assert p["supplier_references"][0]["number"] == number
        assert p["reference_dimensions"]["compression_height_mm"] == 45.8
    assert parts["block.031"]["quantity"] == 4
    assert parts["block.031"]["mesh_keys"] == ["piston_jet"]
    assert all(p["mesh_keys"] for p in parts.values() if p["group"] == "block")


def test_lubrication_reference_inventory():
    catalog = json.loads((ROOT / "specs/bmm-parts.json").read_text())
    parts = {p["id"]: p for p in catalog["parts"]}
    assert parts["oil.012"]["reference_dimensions"]["teeth"] == 23
    chain = parts["oil.013"]
    assert chain["reference_dimensions"]["links"] == 46
    assert chain["status"] == "partial"
    assert chain["mesh_keys"] == ["oil_drive_chain"]
    assert parts["oil.018"]["reference_dimensions"]["opening_pressure_bar"] == 12
    assert parts["block.032"]["reference_dimensions"]["opening_pressure_bar"] == [2.5, 3.2]
    assert parts["oil.030"]["reference_dimensions"]["nominal_switch_pressure_bar"] == 0.7
    assert parts["oil.033"]["quantity"] == 2
    assert all(p["mesh_keys"] for p in parts.values() if p["group"] == "oil")
    for part_id in ("oil.033", "oil.035", "oil.039"):
        assert parts[part_id]["status"] in ("partial", "represented")
        assert parts[part_id]["evidence"]
    assert parts["oil.002"]["status"] == "represented"
    assert parts["oil.002"]["mesh_keys"] == ["oil_sump_gasket"]


def test_bmm_turbo_egr_and_vacuum_inventory():
    catalog = json.loads((ROOT / "specs/bmm-parts.json").read_text())
    parts = {p["id"]: p for p in catalog["parts"]}
    manifold, turbine = parts["air_exhaust.001"], parts["air_exhaust.002"]
    assert manifold["mesh_keys"] == turbine["mesh_keys"] == [
        "exhaust_manifold_turbine_housing"]
    assert turbine["supplier_references"][0]["number"] == "GTB1646MV"
    assert all(r["scope"] == "assembly_containing_component"
               for r in turbine["oem_references"])
    assert parts["air_exhaust.024"]["name"] == "EGR valve position sensor G212"
    assert parts["air_exhaust.034"]["name"] == "EGR valve actuator motor V338"
    assert parts["remote.026"]["name"] == "EGR cooler changeover solenoid N345"
    assert parts["air_exhaust.039"]["mesh_keys"] == ["turbo_outlet_clamp"]
    assert parts["air_exhaust.039"]["evidence"]
    for number in (24,25,26,27,28,44):
        p = parts[f"remote.{number:03}"]
        assert p["status"] in {"represented", "partial"}
        assert p["evidence"] and p["mesh_keys"]
    assert parts["remote.026"]["mesh_keys"] == ["vac_n345"]
    assert parts["remote.044"]["mesh_keys"] == ["vac_check", "vac_servo_check"]
    sensor = parts["air_exhaust.024"]
    assert sensor["status"] == "partial"
    assert sensor["mesh_keys"] == ["egr_position_sensor"]
    assert sensor["part_kind"] == "integrated_component"
    assert sensor["evidence"]
    motor = parts["air_exhaust.034"]
    assert motor["status"] == "partial"
    assert motor["mesh_keys"] == ["egr_motor_housing"]
    assert motor["evidence"]
    actuator = parts["air_exhaust.040"]
    assert actuator["status"] == "partial"
    assert actuator["mesh_keys"] == ["egr_bypass_actuator_housing",
                                     "egr_bypass_diaphragm", "egr_bypass_actuator_rod",
                                     "egr_bypass_lever_pin", "egr_bypass_link"]
    assert actuator["evidence"]
    assert actuator["part_kind"] == "integrated_component"
    assert parts["remote.044"]["quantity"] == 2
    assert parts["air_exhaust.016"]["quantity"] == 2


def test_bmm_cooling_inventory_and_optional_vehicle_equipment():
    catalog = json.loads((ROOT / "specs/bmm-parts.json").read_text())
    parts = {p["id"]: p for p in catalog["parts"]}
    thermostat = parts["cooling.002"]
    dims = thermostat["reference_dimensions"]
    assert (dims["opening_temperature_c"], dims["fully_open_temperature_c"],
            dims["min_stroke_mm"]) == (87, 102, 7)
    assert any(r["number"] == "03G121113A" and
               r["confidence"] == "engine_code_match"
               for r in thermostat["oem_references"])
    for part_id in ("cooling.005", "cooling.017", "remote.046",
                    "remote.047", "remote.048"):
        assert parts[part_id]["quantity"] == 1
        assert parts[part_id]["evidence"]
    for part_id in ("cooling.018", "remote.053", "remote.054"):
        p = parts[part_id]
        assert p["scope"] == "vehicle"
        assert p["quantity"] is None
        assert p["quantity_note"]
    assert parts["remote.051"]["quantity"] == 2
    assert parts["air_exhaust.028"]["quantity"] == 2


def test_bmm_electrical_and_accessory_inventory():
    catalog = json.loads((ROOT / "specs/bmm-parts.json").read_text())
    parts = {p["id"]: p for p in catalog["parts"]}
    for part_id, code in (("remote.031", "G235"), ("remote.055", "G448"),
                          ("remote.056", "G495"), ("remote.034", "G39"),
                          ("remote.058", "G81"), ("remote.035", "J248"),
                          ("remote.039", "J179")):
        p = parts[part_id]
        assert code in p["name"]
        assert p["quantity"] == 1
        assert any(e["source_id"] == "electrical" for e in p["evidence"])
    assert parts["remote.064"]["quantity"] is None
    assert parts["accessory.007"]["status"] == "partial"
    assert parts["accessory.012"]["reference_dimensions"]["ribs"] == 6
    assert parts["accessory.012"]["reference_dimensions"]["nominal_length_mm"] == 1050
    assert all(r["scope"] == "assembly_containing_component"
               for r in parts["accessory.010"]["oem_references"])


def test_catalog_navigation_hierarchy_and_quantity_semantics():
    catalog = json.loads((ROOT / "specs/bmm-parts.json").read_text())
    nodes = {n["id"]: n for n in catalog["nodes"]}
    parts = {p["id"]: p for p in catalog["parts"]}
    assert len(nodes) == len(catalog["nodes"])
    assert not nodes.keys() & parts.keys()
    for n in nodes.values():
        assert n["kind"] in {"group", "assembly"}
        assert "quantity" not in n and "mesh_keys" not in n
        if n["kind"] == "group":
            assert n["parent_id"] is None
            assert n["id"] == "group." + n["group"]
        else:
            assert n["parent_id"] in nodes
        seen = set()
        cursor = n
        while cursor is not None:
            assert cursor["id"] not in seen
            seen.add(cursor["id"])
            assert cursor["group"] == n["group"]
            cursor = nodes[cursor["parent_id"]] if cursor["parent_id"] else None
    for p in parts.values():
        assert nodes[p["parent_id"]]["group"] == p["group"]
        assert p["part_kind"] in {"component", "component_family",
                                  "integrated_component", "service_assembly",
                                  "material_interface"}
        assert p["quantity_basis"] == (
            "unresolved" if p["quantity"] is None else "nominal_per_engine")
        if p["quantity"] is None:
            assert p["quantity_note"].strip()
        applicability = p["applicability"]
        assert applicability["status"] in {"reference_configuration",
                                           "conditional", "variant_unresolved"}
        if applicability["status"] != "reference_configuration":
            assert applicability["condition"].strip()
    assert parts["air_exhaust.001"]["parent_id"] == "assembly.turbo"
    assert parts["air_exhaust.002"]["parent_id"] == "assembly.turbo"
    assert parts["oil.002"]["part_kind"] == "material_interface"
    assert parts["pd.024"]["part_kind"] == "component_family"
    assert parts["remote.048"]["part_kind"] == "integrated_component"
    assert parts["remote.053"]["applicability"]["status"] == "conditional"


def test_factory_valve_dimensions_and_review_provenance():
    catalog = json.loads((ROOT / "specs/bmm-parts.json").read_text())
    parts = {p["id"]: p for p in catalog["parts"]}
    sources = {s["id"] for s in catalog["sources"]}
    assert set(catalog["source_review"]["checked_source_ids"]) <= sources
    for part_id, diameter, stem, length in (
        ("head.009", 35.95, 6.980, 89.45),
        ("head.010", 31.45, 6.965, 89.05),
    ):
        dims = parts[part_id]["reference_dimensions"]
        assert (dims["head_diameter_mm"], dims["stem_diameter_mm"],
                dims["length_mm"], dims["seat_angle_deg"]) == (
                    diameter, stem, length, 45)
        assert "bmm_valve_dimensions" in dims["source_ids"]
    assert "bmm_chain_tecdoc" in parts["oil.013"]["reference_dimensions"]["source_ids"]


def test_refinement_catalog_mapping_scope():
    parts = {p["id"]: p for p in json.loads(
        (ROOT / "specs/bmm-parts.json").read_text())["parts"]}
    mapping = {
        "block.001": "block",
        "oil.001": "oil_sump",
        "oil.015": "oil_filter_adapter",
        "air_exhaust.001": "exhaust_manifold_turbine_housing",
        "air_exhaust.002": "exhaust_manifold_turbine_housing",
        "air_exhaust.005": "turbo_compressor_housing",
        "air_exhaust.011": "turbo_support",
        "air_exhaust.022": "egr_valve_and_pipe",
        "air_exhaust.023": "egr_valve_and_pipe",
        "accessory.004": "accessory_mount_bracket"
    }
    for part_id, key in mapping.items():
        assert key in parts[part_id]["mesh_keys"]
        assert parts[part_id]["mapping_note"].strip()
    assert parts["air_exhaust.022"]["status"] == "partial"
    assert "not a functional N18" in parts["air_exhaust.022"]["mapping_note"]
    assert parts["air_exhaust.023"]["status"] == "partial"


def test_fuel_filter_cartridge_mapping():
    parts={p["id"]:p for p in json.loads((ROOT/"specs/bmm-parts.json").read_text())["parts"]}
    assert parts["remote.015"]["mesh_keys"]==["fuel_filter_element","fuel_filter_core"]
    assert parts["remote.016"]["mesh_keys"]==["fuel_filter_lid"]
    assert parts["remote.016"]["status"]=="partial"


def test_egr_poppet_mapping():
    parts={p["id"]:p for p in json.loads((ROOT/"specs/bmm-parts.json").read_text())["parts"]}
    assert parts["air_exhaust.033"]["mesh_keys"]==["egr_poppet"]
    assert parts["air_exhaust.033"]["status"]=="partial"


def test_hot_charge_catalog_identifies_three_separate_parts():
    catalog = json.loads((ROOT / 'specs/bmm-parts.json').read_text())
    parts = {p['id']: p for p in catalog['parts']}
    for part_id, mesh, number in [
        ('remote.068', 'compressor_hose', '3C0145828K'),
        ('remote.010', 'charge_pipe_hot', '3C0145840C'),
        ('remote.069', 'inlet_hose', '3C0145832D'),
    ]:
        part = parts[part_id]
        assert part['parent_id'] == 'assembly.charge_air'
        assert part['mesh_keys'] == ([mesh, 'compressor_ferrule'] if part_id == 'remote.068' else [mesh])
        assert number in {ref['number'] for ref in part['oem_references']}


def test_02q_flywheel_screens_are_separate_from_the_rotating_flywheel():
    catalog = json.loads((ROOT / 'specs/bmm-parts.json').read_text())
    parts = {p['id']: p for p in catalog['parts']}
    for part_id, mesh, number in [
        ('accessory.149', 'q02_intermediate_plate', '03L103647F'),
        ('accessory.150', 'q02_flywheel_shield', '038103648H'),
    ]:
        part = parts[part_id]
        assert part['parent_id'] == 'assembly.case'
        assert part['mesh_keys'] == [mesh]
        assert mesh not in parts['block.025']['mesh_keys']
        assert part['quantity'] == 1
        assert 'G0L' in part['applicability']['condition']
        assert any(ref['number'] == number and ref['confidence'] == 'candidate'
                   for ref in part['oem_references'])


def test_chassis_catalog_matches_installed_1z_4x4_corners():
    catalog = json.loads((ROOT / 'specs/bmm-parts.json').read_text())
    parts = {p['id']: p for p in catalog['parts'] if p['group'] == 'chassis'}
    assert len(parts) == 63
    # All four installed corners have dedicated geometry. Unlike a shared
    # casting or a detached study, each of these keys occurs exactly once.
    actual = {}
    for p in parts.values():
        assert p['scope'] == 'vehicle' and p['evidence'] and p['mapping_note']
        assert p['quantity'] == len(p['mesh_keys'])
        for key in p['mesh_keys']:
            assert key not in actual
            actual[key] = p['parent_id']
    expected = {'susp_rear_frame': 'assembly.suspension_rear',
                'susp_rear_bar': 'assembly.suspension_rear'}
    for corner in ('fl', 'fr', 'rl', 'rr'):
        front = corner.startswith('f')
        suspension = 'assembly.suspension_front' if front else 'assembly.suspension_rear'
        for item in ('rim', 'tyre', 'cap', 'valve', *(f'bolt_{i}' for i in range(1, 6))):
            expected[f'wheel_{corner}_{item}'] = 'assembly.wheels'
        for item in ('disc', 'caliper'):
            expected[f'susp_{corner}_{item}'] = 'assembly.brakes'
        specific = ('ball', 'bush', 'pivot', 'bracket', 'pinch') if front else (
            'upper', 'toe', 'trailing', 'seat', 'upper_inner_pin', 'upper_outer_pin',
            'toe_inner_pin', 'toe_outer_pin', 'lower_inner_pin', 'lower_outer_pin',
            'trailing_bracket', 'trailing_pin', 'trailing_bolt_1', 'trailing_bolt_2',
            'damper_bolt', 'bar_bush', 'bar_clamp')
        for item in ('carrier', 'bearing', 'damper', 'rod', 'mount', 'spring', 'lower', 'link', *specific):
            expected[f'susp_{corner}_{item}'] = suspension
    for key in ('rack','slide'):
        expected['susp_f_'+key]='assembly.suspension_front'
    for side in 'lr':
        for key in ('tie','tip','bellows'):
            expected['susp_f'+side+'_'+key]='assembly.suspension_front'
    assert len(actual) == 130
    assert actual == expected
    assert not actual.keys() & {k for p in catalog['parts'] if p['group'] != 'chassis'
                               for k in p['mesh_keys']}
    wheel = parts['chassis.001']['reference_dimensions']
    assert (wheel['width_in'], wheel['offset_mm'], wheel['bolt_count'],
            wheel['bolt_circle_mm'], wheel['centre_bore_mm']) == (6.5, 50, 5, 112, 57.1)
    tyre = parts['chassis.002']['reference_dimensions']
    assert tyre['rim_diameter_in'] == wheel['diameter_in'] == 16
    assert (tyre['width_mm'], tyre['aspect_ratio_percent'],
            tyre['load_index'], tyre['speed_symbol']) == (205, 55, 91, 'V')
    assert tyre['nominal_diameter_mm'] == 16 * 25.4 + 2 * 205 * .55
    for part_id, pr, diameter, thickness in (
            ('chassis.032', '1ZE', 288, 25), ('chassis.035', '1KF', 256, 12)):
        p = parts[part_id]
        dims = p['reference_dimensions']
        assert (dims['diameter_mm'], dims['thickness_mm']) == (diameter, thickness)
        assert p['applicability']['status'] == 'variant_unresolved'
        assert pr in p['applicability']['condition']


def test_suspension_mounting_references():
    catalog = json.loads((ROOT / 'specs/bmm-parts.json').read_text())
    chassis = [p for p in catalog['parts'] if p['group'] == 'chassis']
    by_key = {key: p for p in chassis for key in p['mesh_keys']}
    for side, front_bracket, rear_bracket in [
            ('l', '1K0199231J', '1K0505129J'), ('r', '1K0199232J', '1K0505130J')]:
        for key, code in [
                (f'susp_f{side}_bracket', front_bracket),
                (f'susp_r{side}_trailing_bracket', rear_bracket),
                (f'susp_f{side}_pivot', 'N10141003'),
                (f'susp_f{side}_pinch', 'N90954802'),
                (f'susp_r{side}_upper_inner_pin', 'WHT000227'),
                (f'susp_r{side}_lower_inner_pin', 'WHT000228')]:
            refs = by_key[key]['oem_references']
            assert any(ref['number'] == code and ref['confidence'] == 'candidate' for ref in refs)
        assert by_key[f'susp_r{side}_trailing_bolt_1'] == by_key[f'susp_r{side}_trailing_bolt_2']
        forward = by_key[f'susp_f{side}_bush']['reference_dimensions']
        assert (forward['outer_diameter_mm'], forward['bore_mm']) == (40, 12.1)
        bar = by_key['susp_rear_bar']['reference_dimensions']
        bush = by_key[f'susp_r{side}_bar_bush']['reference_dimensions']
        assert bar['outer_diameter_mm'] == bush['bar_diameter_mm'] == 20.7
        assert bar['wall_thickness_mm'] == 2.8
        for axle, length in [('f', 335), ('r', 95.5)]:
            assert by_key[f'susp_{axle}{side}_link']['reference_dimensions']['length_mm'] == length
