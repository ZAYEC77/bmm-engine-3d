import pytest
from models.build import (XS,TM,intake_port_xs,exhaust_port_xs,intake_head_ports,
    exhaust_head_ports,intake_manifold_gasket,exhaust_manifold_gasket,gas_flow_graph)
from models.collision_audit import overlap

@pytest.mark.parametrize('kind,positions,ports,gasket,side',[
    ('intake',intake_port_xs,intake_head_ports,intake_manifold_gasket,1),
    ('exhaust',exhaust_port_xs,exhaust_head_ports,exhaust_manifold_gasket,-1),
])
def test_staggered_port_interfaces(kind,positions,ports,gasket,side):
    expected=positions()
    assert len(expected)==4
    assert [x-c for x,c in zip(expected,XS)] == [side*7,side*7,-side*7,-side*7]
    q=gasket()
    graph=gas_flow_graph()
    for i,(x,p) in enumerate(zip(expected,ports())):
        # The flange opening must retain its center; the asymmetric internal
        # bypass intentionally changes the full passage's center of mass.
        from models.build import box
        bb=p.val().BoundingBox()
        section=p.intersect(box(100,.1,100,(x,66.95,(bb.zmin+bb.zmax)/2)))
        assert section.val().Center().x==pytest.approx(x,abs=1e-6)
        assert overlap(q,p)<=.001
        assert graph['nodes'][f'{kind}_{i}'][0]==pytest.approx(x)

def test_same_side_port_topology_and_separation():
    from models.build import intake_port_z,exhaust_port_z,intake_shapes,exhaust_shapes
    ip,ep=intake_head_ports(),exhaust_head_ports()
    assert intake_port_z()>exhaust_port_z()
    # Same-side topology constrains the external entrance, not the internal endpoint.
    # Exhaust now reaches the valve seat at the center plane; retain the strict
    # positive-side bound for the intake passage.
    # OCCT Boolean results can enlarge bounding boxes by the BRep tolerance.
    # This is a coordinate check only; collision volume gates are unchanged.
    for q in ip+ep:
        assert q.val().BoundingBox().ymax == pytest.approx(67, abs=1e-6)
    for q in ip:
        assert q.val().BoundingBox().ymin == pytest.approx(-TM['intake_seat_end_y'], abs=1e-6)
    for q in ep:
        assert q.val().BoundingBox().ymin == pytest.approx(0, abs=1e-6)
    for a in ip:
        for b in ep:
            assert overlap(a,b)<=.001
            assert a.val().distance(b.val())>0
    for a in intake_shapes().values():
        for b in exhaust_shapes().values():
            assert overlap(a,b)<=.001
    graph=gas_flow_graph()
    assert all(graph['nodes'][f'{kind}_{i}'][1]==67
               for kind in ('intake','exhaust') for i in range(4))
