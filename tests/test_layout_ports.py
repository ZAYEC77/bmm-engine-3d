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
    assert all(side*(x-c)<0 for x,c in zip(expected,XS))
    q=gasket()
    graph=gas_flow_graph()
    for i,(x,p) in enumerate(zip(expected,ports())):
        assert p.val().Center().x==pytest.approx(x,abs=1e-6)
        assert overlap(q,p)<=.001
        assert graph['nodes'][f'{kind}_{i}'][0]==pytest.approx(x)
