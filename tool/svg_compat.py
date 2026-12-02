"""Convert Pixso image fills to shapes supported by Flutter SVG."""
from __future__ import annotations

import copy
import xml.etree.ElementTree as ET

from fontTools.pens.boundsPen import BoundsPen
from fontTools.svgLib.path import parse_path

SVG = "http://www.w3.org/2000/svg"
XLINK = "http://www.w3.org/1999/xlink"
NS = f"{{{SVG}}}"


def shape_bounds(shape):
    if shape.tag == NS + "rect":
        return tuple(float(shape.get(key, "0")) for key in ("x", "y", "width", "height"))
    if shape.tag == NS + "ellipse":
        cx, cy, rx, ry = (float(shape.get(key, "0")) for key in ("cx", "cy", "rx", "ry"))
        return cx-rx, cy-ry, rx*2, ry*2
    if shape.tag == NS + "circle":
        cx, cy, r = (float(shape.get(key, "0")) for key in ("cx", "cy", "r"))
        return cx-r, cy-r, r*2, r*2
    if shape.tag == NS + "path":
        pen = BoundsPen(None)
        try:
            parse_path(shape.get("d", ""), pen)
            if pen.bounds:
                x, y, right, bottom = pen.bounds
                return x, y, right-x, bottom-y
        except (ValueError, AssertionError):
            return None
    return None


def flutter_svg(root):
    images = {node.get("id"): node for node in root.iter(NS+"image")}
    patterns = {}
    for node in root.iter(NS+"pattern"):
        original = node.find(NS+"image")
        use = node.find(NS+"use")
        if original is None and use is not None:
            reference = use.get(f"{{{XLINK}}}href", use.get("href", ""))
            original = images.get(reference[1:])
        if original is not None:
            patterns[node.get("id")] = (original, node.get("image-fill-type", ""))
    clipping = ET.Element(NS+"defs")
    written = 0
    for parent in list(root.iter()):
        for index, child in enumerate(list(parent)):
            if child.tag == NS+"pattern":
                parent.remove(child)
            else:
                fill = child.get("fill", "")
                reference = fill[5:-1] if fill.startswith("url(#") else None
                match = patterns.get(reference)
                bounds = shape_bounds(child) if match is not None else None
                if bounds is None:
                    continue
                original, mode = match
                shape = copy.deepcopy(child)
                style = {key: shape.attrib.pop(key) for key in (
                    "transform", "clip-path", "opacity", "mask"
                ) if key in shape.attrib}
                for key in ("fill", "stroke", "id"):
                    shape.attrib.pop(key, None)
                x, y, width, height = bounds
                if width <= 0 or height <= 0:
                    continue
                name = f"jobby-image-{written}"
                written += 1
                clip = ET.SubElement(clipping, NS+"clipPath", {"id":name})
                clip.append(shape)
                result = ET.Element(NS+"g", style)
                image = ET.SubElement(result, NS+"image", {
                    "x":str(x), "y":str(y), "width":str(width), "height":str(height),
                    "preserveAspectRatio":"none" if mode == "stretch" else "xMidYMid slice", "clip-path":f"url(#{name})",
                    f"{{{XLINK}}}href":original.get(f"{{{XLINK}}}href", "")
                })
                if "opacity" in original.attrib:
                    image.set("opacity", original.get("opacity"))
                parent.remove(child)
                parent.insert(index, result)
    if len(clipping):
        root.insert(0, clipping)
    return root
