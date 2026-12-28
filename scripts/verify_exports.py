"""Smoke-test generated exchange files and viewer payload."""
from collections import Counter
import json
from pathlib import Path
import cadquery as cq
import trimesh
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
exports = ROOT / "exports"
base_names = ("block", "crankshaft", "piston_34", "jet_ball", "jet_spring", "magnetic_track", "thrust_front_upper", "thrust_front_lower", "thrust_rear_upper", "thrust_rear_lower", "q02_bell", "q02_bleeder", "q02_case", "q02_cover", "q02_cap", "q02_flange", "q02_selector", "q02_mount", "right_halfshaft", "front_carrier", "frame_insert", "roll_bar", "frame_console_left", "roll_bush_left", "roll_clamp_left", "frame_console_right", "roll_bush_right", "roll_clamp_right", "dpf_body", "exhaust_front", "pipe_seat_rear", "pipe_screw_rear", "pipe_seat_centre", "pipe_screw_centre", "pipe_seat_front", "pipe_screw_front", "q02_angle", "q02_right", "q02_prop", "q02_support", "flywheel_primary", "starter_ring", "flywheel_secondary", "flywheel_bolt", "oil_gallery_plug", "gearbox_dowel", "piston_jet", "jet_pressure_valve", "coolant_plug", "front_crank_seal", "rear_crank_seal", "front_sealing_flange", "rear_sealing_flange", "crank_encoder", "core_plug", "head_dowel", "engine_speed_sender", "piston", "rod", "pin", "pin_clip_neg", "pin_clip_pos", "rod_bush", "main_bolt_neg", "main_bolt_pos", "rod_bolt_neg", "rod_bolt_pos", "main_cap", "main_shell_upper", "main_shell_lower", "rod_cap", "rod_shell_upper", "rod_shell_lower", "piston_ring_1", "piston_ring_2", "piston_ring_3", "head_gasket", "head_bolt", "head_bolt_washer", "cylinder_head", "camshaft", "mixing_tube", "rail_seal", "cover_screw", "cover_gasket", "filler_seal", "oil_separator", "vent_regulator", "cam_cap", "cam_shell_upper", "cam_shell_lower", "cam_cap_bolt", "cam_seal", "valve_guide", "stem_seal", "seat_intake", "seat_exhaust", "glow_plug", "exhaust_valve", "valve", "tappet", "valve_spring", "valve_spring_retainer", "valve_spring_inner", "valve_spring_seat", "valve_keeper_pos", "valve_keeper_neg", "injector", "injector_plunger", "rocker", "rocker_axis", "rocker_roller", "timing_crank_sprocket", "timing_cam_sprocket", "timing_tensioner", "timing_idler", "timing_tensioner_inner_sleeve", "timing_idler_inner_sleeve", "timing_tensioner_stud", "timing_idler_bolt", "timing_pump_body", "cam_driver", "cam_screw", "crank_center", "timing_upper", "timing_middle", "timing_lower", "timing_back", "guard_clip", "guard_screw", "pump_rotor", "water_bearing", "water_seal", "pump_o_ring", "water_bolt", "cam_center", "hall_rotor", "guard_grommet", "support_bolt", "timing_support", "timing_water_pump", "timing_belt", "oil_sump", "drain_washer", "pump_relief", "pickup_seal", "pump_screw", "pan_screw", "windage_tray", "plate_cooler", "cooler_seal", "cap_seal", "holder_seal", "oil_dipstick", "dip_guide", "dip_seal", "pressure_switch", "level_sender", "sender_screw", "sender_seal", "pump_dowel", "pump_sprocket_bolt", "tension_spring", "dip_funnel", "upper_clip", "lower_clip", "filter_check", "switch_seal", "cooler_plug", "holder_screw", "oil_sump_gasket", "oil_drain_plug", "oil_pickup_tube", "oil_pickup_strainer", "oil_pump_housing", "oil_pump_cover", "oil_pump_drive_gear", "oil_pump_driven_gear", "oil_drive_crank_sprocket", "oil_drive_pump_sprocket", "oil_drive_chain", "oil_drive_chain_tensioner", "oil_filter_adapter", "oil_filter", "oil_filter_cap", "exhaust_manifold_turbine_housing", "exhaust_manifold_gasket", "turbo_center_housing", "turbo_compressor_housing", "turbo_rotor", "turbo_vnt_ring", "turbo_vacuum_actuator", "intake_manifold", "intake_manifold_gasket", "intake_mount_bolt_0", "intake_mount_bolt_1", "intake_mount_bolt_2", "intake_flap_housing", "intake_flap_disc", "egr_valve_and_pipe", "egr_poppet", "egr_cooler", "egr_coolant_feed", "egr_coolant_return", "egr_feed_pipe", "egr_return_pipe", "egr_collector_gasket", "egr_cooler_inlet_gasket", "egr_cooler_outlet_gasket", "egr_bypass_flap", "egr_bypass_lever", "egr_bypass_actuator_housing", "egr_bypass_diaphragm", "egr_bypass_actuator_rod", "egr_bypass_lever_pin", "egr_bypass_link", "egr_motor_housing", "egr_gear_case", "egr_position_sensor", "egr_gear_0", "egr_gear_1", "egr_gear_2", "egr_gear_3", "intercooler_core", "intercooler_inlet_tank", "intercooler_outlet_tank", "charge_pipe_hot", "compressor_hose", "compressor_ferrule", "inlet_hose", "hot_rear_lock", "hot_rear_seal", "hot_front_band", "charge_pipe_cold", "turbo_oil_feed_line", "turbo_oil_return_line", "turbo_support", "turbo_linkage", "turbo_shield_upper", "turbo_shield_lower", "turbo_shield_support", "accessory_crank_damper_hub", "accessory_crank_damper_ring", "accessory_crank_damper_elastomer", "accessory_mount_bracket", "alternator_housing", "alternator_rotor", "alternator_pulley", "ac_compressor_housing", "ac_compressor_pulley", "accessory_tensioner_arm", "accessory_tensioner_roller", "accessory_tensioner_inner_sleeve", "accessory_belt", "air_filter_box", "air_filter_lid", "air_filter_element", "air_filter_to_turbo_duct", "tandem_pump_housing", "tandem_pump_drive", "fuel_filter_housing", "fuel_filter_lid", "fuel_filter_element", "fuel_filter_core", "fuel_supply_line", "fuel_return_line", "valve_cover", "oil_filler_cap", "crankcase_breather_hose", "coolant_flange", "thermostat", "thermostat_housing", "thermostat_seal", "g62", "g62_seal", "coolant_bypass", "flange_seal", "g62_clip", "radiator", "expansion_tank", "tank_return", "tank_vent", "tank_cap", "radiator_upper", "radiator_lower", "v157_motor", "cooler_hose", "flap_hose", "boost_sender", "boost_seal", "cooler_band", "flap_band", "cooler_face_seal", "flap_seal", "cooler_lock", "flap_lock", "cooler_end_seal", "flap_end_seal", "compressor_band", "inlet_lock", "inlet_end_seal", "water_feed", "water_return", "vac_reservoir", "vac_n75", "vac_bracket", "vac_n345", "vac_pump", "vac_supply", "vac_vnt", "vac_bypass", "vac_vent", "vac_booster", "vac_check", "vac_servo_check", "bmm")
catalog = json.loads((ROOT / "specs/bmm-parts.json").read_text())
data = json.loads((ROOT / "viewer/geometry.json").read_text())
expected = {k for part in catalog["parts"] for k in part["mesh_keys"]}
assert len(catalog["parts"]) == 520 and all(p["mesh_keys"] for p in catalog["parts"])
assert len(expected) == 710 and expected == data["meshes"].keys() == data["colors"].keys()
assert set(base_names) - {"bmm"} <= expected
for name in sorted(expected | {"bmm"}):
    path = exports / f"{name}.step"
    assert path.stat().st_size > 100
    imported = cq.importers.importStep(str(path))
    assert imported.val().isValid(), name
    if name not in base_names:
        assert len(imported.solids().vals()) == 1, name
scene = trimesh.load(exports / "bmm.glb", force="scene")
# Exclude only the four optional studies from the installed manual GLB.
options = set(data["optional_keys"])
assert options == {"atf_exchanger", "aux_heater", "aux_supply", "aux_return"}
assert len(data["detail_poses"]) == 162
assert set(data["instances"]) == set(scene.graph.nodes_geometry)
assert len(data["instances"]) == 1018
assert {row[0] for row in data["instances"].values()} == expected - options
counts = Counter(row[0] for row in data["instances"].values())
counts.update(k for k, _, _ in data["detail_poses"] if k in options)
for part in catalog["parts"]:
    # A single service assembly can have many bodies. Repeated catalog
    # quantities, e.g. PD seal sets and paired keepers, count installed pieces.
    occurrences = sum(counts[k] for k in part["mesh_keys"])
    assert occurrences > 0, part["id"]
    if (part["quantity"] or 0) > 1:
        assert occurrences == part["quantity"], (part["id"], occurrences)
for key, name, pos in data["detail_poses"]:
    if key in options:
        assert name not in data["instances"]
    else:
        assert data["instances"][name] == [key, pos, 0]
# Resolve every catalog occurrence back to the exported placement. This
# also checks repeated parts and detects missing transforms on shared meshes.
rotation = trimesh.transformations.rotation_matrix(-np.pi/2, [1, 0, 0])
for name, (key, loc, angle) in data["instances"].items():
    transform, gid = scene.graph[name]
    want = trimesh.transformations.rotation_matrix(np.radians(angle), [1,0,0])
    want[:3,3] = np.asarray(loc)/1000
    np.testing.assert_allclose(transform[:3,3], (rotation @ want)[:3,3], atol=1e-6, err_msg=name)
    # Different trimesh versions store the mm-to-m scale in the matrix
    # or bake it into the vertex coordinates. Validate both together.
    linear = transform[:3, :3]
    scale = np.linalg.norm(linear[:, 0])
    np.testing.assert_allclose(linear/scale, (rotation @ want)[:3,:3], atol=1e-6, err_msg=name)
    # Valve coils are regenerated at the assembled lift for this cylinder.
    if key not in ("valve_spring","valve_spring_inner"):
        geometry = scene.geometry[gid]
        template = data["meshes"][key]
        assert len(geometry.faces) == len(template["faces"]) > 0, name
        vertices = np.asarray(template["vertices"])
        np.testing.assert_allclose(geometry.bounds*scale*1000,
                                   [vertices.min(0), vertices.max(0)], atol=.001, err_msg=name)
drive = data["drivetrain"]
# The intermediate plate and the small shield stay fixed as the flywheel turns.
for key in ("q02_intermediate_plate", "q02_flywheel_shield"):
    assert data["instances"][key] == [key, [0, 0, 0], 0], key
    assert key not in drive["axes"], key
assert len(drive["keys"]) == len(set(drive["keys"])) == 278
assert all(data["instances"][key] == [key, [0, 0, 0], 0] for key in drive["keys"])
assert set(drive["axes"]) <= set(data["instances"])
assert all(set(speeds) == set(drive["axes"]) for speeds in drive["rates"].values())
# GLB maps CAD (x,y,z) to (x,z,-y). Keep the independent wheel stations
# in vehicle coordinates, so a swapped axle, wheel side or ET is visible.
for axle, y, track in (("f", 200, 1541), ("r", 2778, 1514)):
    for side, sign in (("l", 1), ("r", -1)):
        name = f"wheel_{axle}{side}_tyre"
        transform, gid = scene.graph[name]
        bounds = scene.geometry[gid].copy().apply_transform(transform).bounds * 1000
        np.testing.assert_allclose(bounds.mean(axis=0), (85 + sign*track/2, -77, -y),
                                   atol=.1, err_msg=name)
        np.testing.assert_allclose(bounds[1] - bounds[0], (205, 631.9, 631.9),
                                   atol=.15, err_msg=name)
# Check the oil pan independently of the tyre contact plane.
floor = data["spec"]["lubrication_model"]["sump_bottom"]
transform, gid = scene.graph["oil_sump"]
pan = scene.geometry[gid].copy().apply_transform(transform)
np.testing.assert_allclose(pan.bounds[0, 1]*1000, floor, atol=.15)
np.testing.assert_allclose(scene.bounds[:, 0]*1000, [-788, 958], atol=.1)
np.testing.assert_allclose(scene.bounds[:, 1]*1000, [-392.95, 442], atol=.15)
# Rear tyre at Y=3093.95, charge pipe lock at Y=-403.8.
np.testing.assert_allclose(scene.extents*1000, [1746, 834.95, 3497.75], atol=.15)
# Each oil seal has its own seat. The charge seal is already
# in assembly coordinates. Confirm actual GLB placement after mm -> m and
# the viewer's -90 degree X rotation, independently of the collision audit.
for key, center, size in [
    ('cooler_seal', (0, 0, 0), (46, 46, 1.5)),
    ('cooler_plug_seal', (0, 0, 0), (36.8, 36.8, 1)),
    ('cap_stem_seal', (0, 0, 0), (20.3, 20.3, 2.4)),
    ('cooler_face_seal', (-436.5, -230, 215), (43, 2, 43)),
]:
    vertices = np.asarray(data['meshes'][key]['vertices'])
    np.testing.assert_allclose((vertices.min(0) + vertices.max(0))/2, center, atol=.1)
    np.testing.assert_allclose(np.ptp(vertices, axis=0), size, atol=.15)
for node, expected in [
    ('cooler_seal', (100, -36.25, 134)),
    ('cooler_plug_seal', (100, -76.5, 134)),
    ('cap_stem_seal', (100, 37, 145)),
    ('cooler_face_seal', (-436.5, 215, 230)),
]:
    transform, geometry = scene.graph[node]
    bounds = scene.geometry[geometry].copy().apply_transform(transform).bounds
    np.testing.assert_allclose(bounds.mean(axis=0)*1000, expected, atol=.1, err_msg=node)
for name, mesh in data["meshes"].items():
    assert mesh["vertices"] and mesh["faces"], name
    assert all(len(f) == 3 and min(f) >= 0 and max(f) < len(mesh["vertices"]) for f in mesh["faces"]), name
assert data['gas_flow']['edges'] and any(e['physical'] for e in data['gas_flow']['edges'])
assert any(not e['physical'] for e in data['gas_flow']['edges'])
assert data['oil_flow']['edges'] and any(e['physical'] for e in data['oil_flow']['edges'])
assert any(not e['physical'] for e in data['oil_flow']['edges'])
assert data['timing_path']['teeth']==120 and data['timing_path']['width']==30
assert abs(data['timing_path']['length']-120*data['timing_path']['pitch'])<.01

# The low-pressure fuel animation uses CAD samples in pump-to-filter order.
accessory = data['spec']['accessory_model']
assert len(data['fuel_paths']) == 2
for side, points in zip((1, -1), data['fuel_paths']):
    track = np.asarray(points)
    assert track.ndim == 2 and track.shape[1] == 3 and len(track) > 2
    assert np.isfinite(track).all() and (np.linalg.norm(np.diff(track, axis=0), axis=1) > 0).all()
    assert np.allclose(track[-1], [accessory['fuel_filter_x'],
                                   accessory['fuel_filter_y'] + side*accessory['tandem_fuel_port_y'],
                                   accessory['fuel_filter_top']])
print("STEP, GLB and geometry payload smoke checks passed")
