"""K8: put both sliding arrows on the public canopy side of the threshold."""
def build(root):
    owner=next(g for g in root.iter() if g.get("data-object-id")=="door-7")
    face=owner[0]
    assert face.get("data-sliding-door")=="door-7"
    ops=[]
    for leaf in (1,2):
        arrow=face[leaf][1]
        assert arrow.tag.endswith("path") and arrow.get('d','').startswith('M.08 .32H')
        if arrow.get('transform')=='translate(0 -0.86)':continue
        assert arrow.get('transform') is None
        ops.append(dict(op="set_attributes",object_id="door-7",target=[0,leaf,1],attributes={"transform":"translate(0 -0.86)"}))
    if ops:
        # The annotation now differs from the previous source. Retain the
        # historical statement about the location and its uncertainty.
        ops.append(dict(op="set_attributes", object_id="door-7",target="self",attributes={"data-source":"Šiaurinis įėjimas pagal ankstesnę naudotojo žymą. Angos vieta ir plotis apytiksliai. K8 krypties rodyklės perkeltos į stogelio pusę kaip prie pietinio įėjimo. Angos, stogo ir varčių kontūrai išsaugoti."}))
    return ops

