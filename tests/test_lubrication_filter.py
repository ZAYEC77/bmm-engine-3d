import pytest
from models.build import (LM,block,oil_filter_adapter,oil_filter,oil_filter_cap,
    filter_feed_void,filter_return_void)
from models.collision_audit import overlap

def test_filter_solid_validity():
    for q in (oil_filter_adapter(),oil_filter(),oil_filter_cap()):
        assert q.val().isValid()
        assert len(q.solids().vals())==1
    bb=oil_filter().val().BoundingBox()
    assert bb.zlen==pytest.approx(141)
    assert bb.xlen==pytest.approx(71)

def test_filter_inlet_outlet_separation():
    housing=oil_filter_adapter()
    feed,ret=filter_feed_void(),filter_return_void()
    assert overlap(feed,ret)<=.001
    assert overlap(housing,feed)<=.001
    assert overlap(housing,ret)<=.001
    assert feed.val().BoundingBox().ymin<95
    assert ret.val().BoundingBox().ymin<95
    assert overlap(oil_filter(),feed)<=.001
    assert overlap(oil_filter(),ret)<=.001

def test_filter_port_axial_clearance():
    feed,ret=filter_feed_void(),filter_return_void()
    element=oil_filter()
    assert feed.val().BoundingBox().zmax<=LM['filter_element_bottom']-1+1e-7
    assert overlap(feed,element)<=.001
    assert overlap(ret,element)<=.001
    assert overlap(feed,ret)<=.001
    assert oil_filter_adapter().val().isValid()

def test_filter_mount_fit():
    housing=oil_filter_adapter()
    casting=block()
    assert overlap(housing,casting)<=.001
    assert housing.val().distance(casting.val())==pytest.approx(0,abs=1e-6)
    cap=oil_filter_cap()
    assert overlap(housing,cap)<=.001
    assert housing.val().distance(cap.val())==pytest.approx(0,abs=1e-6)

def test_filter_clearance():
    housing,element,cap=oil_filter_adapter(),oil_filter(),oil_filter_cap()
    assert overlap(housing,element)<=.001
    assert overlap(cap,element)<=.001
    assert cap.val().distance(element.val())>=.15
