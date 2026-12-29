import pytest
from models.build import (LM,D,HEAD_Z,block,cylinder_head,head_gasket,
    gallery_block_voids,gallery_head_voids,gallery_drain_void,
    gallery_block_routes,gallery_drill,oil_flow_graph,filter_feed_void,
    filter_return_void,pump_discharge_void,oil_pickup_tube,lubrication_shapes)
from expected_assembly import AUDIT_INSTANCES
from models.collision_audit import overlap,volume,prepare,moving

@pytest.mark.parametrize('generator,void_generator',[
    (block,gallery_block_voids),(cylinder_head,gallery_head_voids)])
def test_physical_gallery_void_continuity(generator,void_generator):
    original,modified=generator(False),generator()
    assert modified.val().isValid()
    assert len(modified.solids().vals())==1
    assert volume(modified)<volume(original)
    for q in void_generator():
        assert overlap(original,q)>1
        assert overlap(modified,q)<=.001

def test_gallery_route_connectivity():
    routes=gallery_block_voids()
    for i in (0,3):
        assert overlap(routes[i],routes[i+1])>0
        assert overlap(routes[i+1],routes[i+2])>0
    for q in routes[:3]:
        for v in routes[3:]:
            assert overlap(q,v)<=.001
    head=gallery_head_voids()
    assert all(overlap(head[0],q)>0 for q in head[1:])

def test_gallery_filter_and_pump_interfaces():
    q=gallery_block_voids()
    assert overlap(q[2],filter_feed_void())>0
    assert overlap(q[5],filter_return_void())>0
    graph=oil_flow_graph()
    assert graph['nodes']['pump_out'][0]==pytest.approx(LM['pump_gear_x'])
    assert pump_discharge_void().val().BoundingBox().zmin<=graph['nodes']['pump_out'][2]
    assert any(e['source']=='pump_out' and not e['physical'] for e in graph['edges'])

def test_gallery_preserves_bearing_interfaces():
    from models.build import MAIN_XS,HOUSING,S,cyl
    original,modified=block(False),block()
    for x in MAIN_XS:
        probe=cyl(HOUSING/2+2,S['main_support_model']['saddle_width'],(x,0,0),'x')
        assert overlap(original,probe)==pytest.approx(overlap(modified,probe),abs=.001)
    drain=gallery_drain_void()
    for fn in (block,head_gasket,cylinder_head):
        assert overlap(fn(False),drain)>0
        assert overlap(fn(),drain)<=.001
        assert fn().val().isValid()
        assert len(fn().solids().vals())==1

def test_oil_graph_reachable_and_returns_to_sump():
    graph=oil_flow_graph()
    adjacency={n:set() for n in graph['nodes']}
    for e in graph['edges']:
        assert list(e['points'][0])==graph['nodes'][e['source']]
        assert list(e['points'][-1])==graph['nodes'][e['target']]
        adjacency[e['source']].add(e['target'])
    def reach(start):
        seen=set()
        todo=[start]
        while todo:
            n=todo.pop()
            if n not in seen:
                seen.add(n);todo.extend(adjacency[n]-seen)
        return seen
    assert reach('sump')==set(adjacency)
    assert all('sump' in reach(n) for n in adjacency)

def test_flow_overlay_not_counted_as_component():
    fixed,templates,shaft=prepare()
    assert len(fixed)+len(moving(templates,shaft,0)) == AUDIT_INSTANCES
    assert not set(oil_flow_graph()['nodes']) & set(lubrication_shapes())


def test_head_gallery_step_roundtrip(tmp_path):
    import cadquery as cq
    path=tmp_path/'cylinder_head.step'
    original=cylinder_head()
    cq.exporters.export(original,str(path))
    restored=cq.importers.importStep(str(path))
    assert restored.val().isValid()
    assert len(restored.solids().vals())==1
    a,b=volume(original),volume(restored)
    if abs(a-b)>abs(a)*1e-6:
        precise=lambda part:sum(s.Volume(tol=1e-7) for s in part.solids().vals())
        a,b=precise(original),precise(restored)
    assert b==pytest.approx(a,rel=1e-6)
    for void in gallery_head_voids():
        assert overlap(restored,void)<=.001

def test_head_gallery_square_branch_dimensions():
    main,*branches=gallery_head_voids()
    assert len(branches)==4
    for branch in branches:
        bb=branch.val().BoundingBox()
        assert bb.xlen==pytest.approx(LM['gallery_head_branch_side'])
        assert bb.zlen==pytest.approx(LM['gallery_head_branch_side'])
        assert overlap(main,branch)>0
