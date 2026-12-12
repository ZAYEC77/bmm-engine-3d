"""Smoke-test generated exchange files and viewer payload."""
import json
from pathlib import Path
import cadquery as cq
import trimesh
ROOT = Path(__file__).resolve().parents[1]
exports = ROOT / "exports"
for name in ("block", "crankshaft", "piston", "rod", "pin", "pin_clip_neg", "pin_clip_pos", "rod_bush", "main_bolt_neg", "main_bolt_pos", "rod_bolt_neg", "rod_bolt_pos", "main_cap", "main_shell_upper", "main_shell_lower", "rod_cap", "rod_shell_upper", "rod_shell_lower", "piston_ring_1", "piston_ring_2", "piston_ring_3", "head_gasket", "cylinder_head", "camshaft", "valve", "tappet", "valve_spring", "valve_spring_retainer", "valve_keeper_pos", "valve_keeper_neg", "injector", "injector_plunger", "rocker", "rocker_axis", "rocker_roller", "timing_crank_sprocket", "timing_cam_sprocket", "timing_tensioner", "timing_idler", "timing_water_pump", "timing_belt", "oil_sump", "oil_sump_gasket", "oil_drain_plug", "oil_pickup_tube", "oil_pickup_strainer", "oil_pump_housing", "oil_pump_cover", "oil_pump_drive_gear", "oil_pump_driven_gear", "oil_drive_crank_sprocket", "oil_drive_pump_sprocket", "oil_drive_chain", "oil_drive_chain_tensioner", "oil_filter_adapter", "oil_filter", "oil_filter_cap", "exhaust_manifold_turbine_housing", "exhaust_manifold_gasket", "turbo_center_housing", "turbo_compressor_housing", "turbo_rotor", "turbo_vnt_ring", "turbo_vacuum_actuator", "intake_manifold", "intake_manifold_gasket", "intake_flap_housing", "intake_flap_disc", "egr_valve_and_pipe", "intercooler_core", "intercooler_inlet_tank", "intercooler_outlet_tank", "charge_pipe_hot", "charge_pipe_cold", "turbo_oil_feed_line", "turbo_oil_return_line", "turbo_support", "accessory_crank_damper_hub", "accessory_crank_damper_ring", "accessory_crank_damper_elastomer", "accessory_mount_bracket", "alternator_housing", "alternator_rotor", "alternator_pulley", "ac_compressor_housing", "ac_compressor_pulley", "accessory_tensioner_arm", "accessory_tensioner_roller", "accessory_belt", "air_filter_box", "air_filter_lid", "air_filter_element", "air_filter_to_turbo_duct", "tandem_pump_housing", "tandem_pump_drive", "fuel_filter_housing", "fuel_supply_line", "fuel_return_line", "valve_cover", "oil_filler_cap", "crankcase_breather_hose", "bmm"):
    path = exports / f"{name}.step"
    assert path.stat().st_size > 100
    imported = cq.importers.importStep(str(path))
    assert imported.val().isValid(), name
scene = trimesh.load(exports / "bmm.glb", force="scene")
assert len(scene.graph.nodes_geometry) == 217
assert 1.1 < max(scene.extents) < 1.2, scene.extents  # remote charge-air installation
data = json.loads((ROOT / "viewer/geometry.json").read_text())
assert set(data["meshes"]) == {"block", "crankshaft", "piston", "rod", "pin", "pin_clip_neg", "pin_clip_pos", "rod_bush", "main_bolt_neg", "main_bolt_pos", "rod_bolt_neg", "rod_bolt_pos", "main_cap", "main_shell_upper", "main_shell_lower", "rod_cap", "rod_shell_upper", "rod_shell_lower", "piston_ring_1", "piston_ring_2", "piston_ring_3", "head_gasket", "cylinder_head", "camshaft", "valve", "tappet", "valve_spring", "valve_spring_retainer", "valve_keeper_pos", "valve_keeper_neg", "injector", "injector_plunger", "rocker", "rocker_axis", "rocker_roller", "timing_crank_sprocket", "timing_cam_sprocket", "timing_tensioner", "timing_idler", "timing_water_pump", "timing_belt", "oil_sump", "oil_sump_gasket", "oil_drain_plug", "oil_pickup_tube", "oil_pickup_strainer", "oil_pump_housing", "oil_pump_cover", "oil_pump_drive_gear", "oil_pump_driven_gear", "oil_drive_crank_sprocket", "oil_drive_pump_sprocket", "oil_drive_chain", "oil_drive_chain_tensioner", "oil_filter_adapter", "oil_filter", "oil_filter_cap", "exhaust_manifold_turbine_housing", "exhaust_manifold_gasket", "turbo_center_housing", "turbo_compressor_housing", "turbo_rotor", "turbo_vnt_ring", "turbo_vacuum_actuator", "intake_manifold", "intake_manifold_gasket", "intake_flap_housing", "intake_flap_disc", "egr_valve_and_pipe", "intercooler_core", "intercooler_inlet_tank", "intercooler_outlet_tank", "charge_pipe_hot", "charge_pipe_cold", "turbo_oil_feed_line", "turbo_oil_return_line", "turbo_support", "accessory_crank_damper_hub", "accessory_crank_damper_ring", "accessory_crank_damper_elastomer", "accessory_mount_bracket", "alternator_housing", "alternator_rotor", "alternator_pulley", "ac_compressor_housing", "ac_compressor_pulley", "accessory_tensioner_arm", "accessory_tensioner_roller", "accessory_belt", "air_filter_box", "air_filter_lid", "air_filter_element", "air_filter_to_turbo_duct", "tandem_pump_housing", "tandem_pump_drive", "fuel_filter_housing", "fuel_supply_line", "fuel_return_line", "valve_cover", "oil_filler_cap", "crankcase_breather_hose"}
for name, mesh in data["meshes"].items():
    assert mesh["vertices"] and mesh["faces"], name
    assert all(len(f) == 3 and min(f) >= 0 and max(f) < len(mesh["vertices"]) for f in mesh["faces"]), name
assert data['gas_flow']['edges'] and any(e['physical'] for e in data['gas_flow']['edges'])
assert any(not e['physical'] for e in data['gas_flow']['edges'])
assert data['oil_flow']['edges'] and any(e['physical'] for e in data['oil_flow']['edges'])
assert any(not e['physical'] for e in data['oil_flow']['edges'])
assert data['timing_path']['teeth']==104
assert abs(data['timing_path']['length']-104*data['timing_path']['pitch'])<.01
print("STEP, GLB and geometry payload smoke checks passed")
