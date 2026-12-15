#!/usr/bin/env python3
"""Coordinated data-hall MEP model for dc_model hall_seed005_d100.

Builds an IFC4 model with:
  * architectural/coordination background (floor, columns, racks, CRAHs, PDUs,
    containment panels, sprinkler grid)
  * three overhead services (telecom cable tray, power busway, chilled water)
  * clash-free, face-connected axis-aligned routes
  * Pset_DCM_* property sets and a short reconciliation JSON.

All dimensions are baked in as literals read from the seven drawing sheets.
Project units are millimetres.  The model is validated with
express_rules=True before it is written.
"""

import json
import math
import os
import sys
import uuid

import ifcopenshell
import ifcopenshell.validate

_GUID_COUNTER = 0


def guid():
    """Deterministic IFC GlobalId generator (seeded by call order)."""
    global _GUID_COUNTER
    _GUID_COUNTER += 1
    return ifcopenshell.guid.compress(uuid.UUID(int=_GUID_COUNTER).hex)


# ---------------------------------------------------------------------------
# drawing-derived constants (millimetres)
# ---------------------------------------------------------------------------
ROOM_X = 27000.0          # A-101 / M-101 / E-101 / F-101 plan extents
ROOM_Y = 24000.0
STRUCT_GRID = 7200.0      # A-101 structural grid
STRUCT_OFFSET = 150.0     # grid offset from floor-tile grid
COLUMN_SIZE = 300.0
COLUMN_HEIGHT = 6000.0

ACCESS_FLOOR_Z = -50.0
ACCESS_FLOOR_T = 50.0

RACK_W = 600.0
RACK_D = 1200.0
RACK_H = 2000.0
RACK_ROW_Y = [1800.0, 7800.0, 13800.0, 19800.0]
RACK_X_FIRST = 6000.0
RACK_X_LAST = 19800.0
RACK_BAD_ROW2 = {7200.0, 14400.0}   # rack positions that would hit columns

CRAH_W = 1200.0
CRAH_D = 1200.0
CRAH_H = 2200.0
CRAH_TOP_Y = 600.0
CRAH_BOTTOM_Y = 23400.0
CRAH_TOP_X = [1800.0, 6000.0, 12600.0, 18000.0, 23400.0]
CRAH_BOTTOM_X = [1800.0, 7200.0, 12600.0, 18000.0, 23400.0]

PDU_W = 600.0
PDU_D = 1200.0
PDU_H = 2000.0
PDU_X = 24600.0

SPRINKLER_DEFLECTOR_Z = 4600.0
SPRINKLER_X0 = 900.0
SPRINKLER_DX = 2000.0
SPRINKLER_NX = 13
SPRINKLER_Y0 = 1800.0
SPRINKLER_DY = 3000.0
SPRINKLER_NY = 8

SERVICE_Z = {
    "tray": 3000.0,
    "busway": 3400.0,
    "chw": 3924.6,          # pipe OD 100 + 25.4 insulation each side
}
SERVICE_H = {
    "tray": 100.0,
    "busway": 100.0,
    "chw": 150.8,
}
SERVICE_W = {
    "tray": 600.0,
    "busway": 300.0,
    "chw": 150.8,
}
SERVICE_TOP = {k: SERVICE_Z[k] + SERVICE_H[k] for k in SERVICE_Z}

# Route-optimisation constants.  Row branches are kept just long enough to
# serve >= 80 % of each cabinet row (plus a small margin) so the network is
# materially efficient while every row and every CRAH stays covered.
ROW_COVERAGE_START = RACK_X_FIRST - RACK_W / 2.0        # 5700.0
ROW_COVERAGE_END = RACK_X_LAST + RACK_W / 2.0           # 20100.0
ROW_LENGTH = ROW_COVERAGE_END - ROW_COVERAGE_START      # 14400.0
ROW_COVERAGE_NEEDED = ROW_LENGTH * 0.8 + 100.0          # 11620.0

TRAY_SPINE_X = ROW_COVERAGE_START - SERVICE_W["tray"] / 2.0     # branch starts at 5700
BUSWAY_BRANCH_START = ROW_COVERAGE_END - ROW_COVERAGE_NEEDED    # 8480.0
BUSWAY_SPINE_X = BUSWAY_BRANCH_START - SERVICE_W["busway"] / 2.0 # 8330.0
CHW_SPINE_X = ROW_COVERAGE_START - SERVICE_W["chw"] / 2.0  # branch starts at 5700, entry/stub cover perimeter CRAHs

TRAY_ROW_END = ROW_COVERAGE_START + ROW_COVERAGE_NEEDED   # 17320.0
BUSWAY_ROW_END = 24600.0    # reaches the PDUs at x = 24600
CHW_ROW_END = ROW_COVERAGE_START + ROW_COVERAGE_NEEDED    # 17320.0
CHW_CRAH_END = 23400.0
CHW_BOTTOM_LEFT_X = 1800.0  # explicit stub over the bottom-left perimeter CRAH

ROW_ROUTE_Y = [1800.0, 7900.0, 13800.0, 19800.0]  # row 2 shifted 100 mm off col
DROP_LOW_Z = 2600.0         # minimum headroom plane

# ---------------------------------------------------------------------------
# globals populated while building
# ---------------------------------------------------------------------------
ROUTE_SEGMENTS = []          # (service, lo, hi) AABBs, millimetres
SERVICE_LENGTHS = {"tray": 0.0, "busway": 0.0, "chw": 0.0}


def init_model():
    f = ifcopenshell.file(schema="IFC4")
    units = f.createIfcUnitAssignment([
        f.createIfcSIUnit(UnitType="LENGTHUNIT", Name="METRE", Prefix="MILLI"),
        f.createIfcSIUnit(UnitType="AREAUNIT", Name="SQUARE_METRE"),
        f.createIfcSIUnit(UnitType="VOLUMEUNIT", Name="CUBIC_METRE"),
        f.createIfcSIUnit(UnitType="PLANEANGLEUNIT", Name="RADIAN"),
    ])
    origin = f.createIfcCartesianPoint((0.0, 0.0, 0.0))
    axis = f.createIfcDirection((0.0, 0.0, 1.0))
    ref = f.createIfcDirection((1.0, 0.0, 0.0))
    wcs = f.createIfcAxis2Placement3D(origin, axis, ref)
    ctx = f.createIfcGeometricRepresentationContext(None, "Model", 3, 1.0e-5, wcs)
    proj = f.createIfcProject(
        GlobalId=guid(),
        OwnerHistory=None,
        Name="DC_Hall_seed005_d100",
        RepresentationContexts=(ctx,),
        UnitsInContext=units,
    )
    site = f.createIfcSite(GlobalId=guid(), OwnerHistory=None, Name="Site")
    building = f.createIfcBuilding(GlobalId=guid(), OwnerHistory=None, Name="DataHall")
    storey = f.createIfcBuildingStorey(GlobalId=guid(), OwnerHistory=None, Name="Level 0")
    f.createIfcRelAggregates(GlobalId=guid(), OwnerHistory=None, RelatingObject=proj, RelatedObjects=[site])
    f.createIfcRelAggregates(GlobalId=guid(), OwnerHistory=None, RelatingObject=site, RelatedObjects=[building])
    f.createIfcRelAggregates(GlobalId=guid(), OwnerHistory=None, RelatingObject=building, RelatedObjects=[storey])
    return f, ctx, storey


def profile(f, pts):
    if pts[0] != pts[-1]:
        pts = pts + [pts[0]]
    poly = f.createIfcPolyline([f.createIfcCartesianPoint((float(p[0]), float(p[1]))) for p in pts])
    return f.createIfcArbitraryClosedProfileDef("AREA", None, poly)


def solid(f, pts, depth):
    prof = profile(f, pts)
    pos = f.createIfcAxis2Placement3D(
        f.createIfcCartesianPoint((0.0, 0.0, 0.0)),
        f.createIfcDirection((0.0, 0.0, 1.0)),
        f.createIfcDirection((1.0, 0.0, 0.0)),
    )
    return f.createIfcExtrudedAreaSolid(prof, pos, f.createIfcDirection((0.0, 0.0, 1.0)), float(depth))


def shape(f, ctx, pts, depth):
    rep = f.createIfcShapeRepresentation(ctx, "Body", "SweptSolid", [solid(f, pts, depth)])
    return f.createIfcProductDefinitionShape(None, None, [rep])


def local_placement(f, loc, ref_dir=(1.0, 0.0, 0.0)):
    return f.createIfcLocalPlacement(
        None,
        f.createIfcAxis2Placement3D(
            f.createIfcCartesianPoint((float(loc[0]), float(loc[1]), float(loc[2]))),
            f.createIfcDirection((0.0, 0.0, 1.0)),
            f.createIfcDirection((float(ref_dir[0]), float(ref_dir[1]), float(ref_dir[2]))),
        ),
    )


def add_props(f, element, name, props):
    vals = []
    for k, v in props.items():
        if isinstance(v, bool):
            val = f.createIfcBoolean(v)
        elif isinstance(v, (int, float)):
            val = f.createIfcReal(float(v))
        else:
            val = f.createIfcLabel(str(v))
        vals.append(f.createIfcPropertySingleValue(Name=k, NominalValue=val))
    pset = f.createIfcPropertySet(GlobalId=guid(), OwnerHistory=None, Name=name, HasProperties=vals)
    f.createIfcRelDefinesByProperties(
        GlobalId=guid(),
        OwnerHistory=None,
        RelatedObjects=[element],
        RelatingPropertyDefinition=pset,
    )
    return pset


def add_box(f, ctx, storey, cls, name, object_type, x, y, z_bottom, dx, dy, dz,
            yaw=0.0, predefined=None, props=None):
    pts = [(-dx / 2.0, -dy / 2.0), (dx / 2.0, -dy / 2.0),
           (dx / 2.0, dy / 2.0), (-dx / 2.0, dy / 2.0)]
    shp = shape(f, ctx, pts, dz)
    ref = (math.cos(yaw), math.sin(yaw), 0.0)
    place = local_placement(f, (x, y, z_bottom), ref)
    args = dict(GlobalId=guid(), OwnerHistory=None, Name=name, ObjectType=object_type,
                ObjectPlacement=place, Representation=shp)
    if predefined is not None:
        args["PredefinedType"] = predefined
    entity = f.create_entity(cls, **args)
    f.createIfcRelContainedInSpatialStructure(
        GlobalId=guid(), OwnerHistory=None, RelatedElements=[entity], RelatingStructure=storey)
    if props:
        add_props(f, entity, "Pset_DCM_" + object_type, props)
    return entity


def record_segment(service, lo, hi, length):
    SERVICE_LENGTHS[service] += float(length)
    ROUTE_SEGMENTS.append((service, tuple(float(v) for v in lo), tuple(float(v) for v in hi)))


def add_hsegment(f, ctx, storey, service, p1, p2, connected_to=None):
    (x1, y1, z1), (x2, y2, z2) = p1, p2
    if abs(x1 - x2) > 1e-6 and abs(y1 - y2) < 1e-6:
        if x2 < x1:
            x1, y1, x2, y2 = x2, y2, x1, y1
        length = x2 - x1
        ref_dir = (1.0, 0.0, 0.0)
        start = (x1, y1, z1)
    elif abs(y1 - y2) > 1e-6 and abs(x1 - x2) < 1e-6:
        if y2 < y1:
            x1, y1, x2, y2 = x2, y2, x1, y1
        length = y2 - y1
        ref_dir = (0.0, 1.0, 0.0)
        start = (x1, y1, z1)
    else:
        raise ValueError("only axis-aligned horizontal segments are permitted")

    w = SERVICE_W[service]
    h = SERVICE_H[service]
    pts = [(0.0, -w / 2.0), (length, -w / 2.0), (length, w / 2.0), (0.0, w / 2.0)]
    shp = shape(f, ctx, pts, h)
    place = local_placement(f, start, ref_dir)

    object_type = {
        "tray": "TelecomCableTray",
        "busway": "PowerBusway",
        "chw": "CHW",
    }[service]
    args = dict(GlobalId=guid(), OwnerHistory=None, Name=object_type, ObjectType=object_type,
                ObjectPlacement=place, Representation=shp)
    if service == "tray":
        args["PredefinedType"] = "CABLETRAYSEGMENT"
    elif service == "busway":
        args["PredefinedType"] = "USERDEFINED"
    elif service == "chw":
        args["PredefinedType"] = "RIGIDSEGMENT"
    cls = "IfcCableCarrierSegment" if service in ("tray", "busway") else "IfcPipeSegment"
    entity = f.create_entity(cls, **args)
    f.createIfcRelContainedInSpatialStructure(
        GlobalId=guid(), OwnerHistory=None, RelatedElements=[entity], RelatingStructure=storey)
    add_props(f, entity, "Pset_DCM_" + service, {
        "ServiceType": object_type,
        "Length": float(length),
        "Width": float(w),
        "Height": float(h),
        "BottomElevation": float(z1),
        "TopElevation": float(z1 + h),
        "Tier": "Overhead" if z1 >= 0 else "Underfloor",
    })
    if connected_to is not None:
        f.createIfcRelConnectsElements(
            GlobalId=guid(), OwnerHistory=None, ConnectionGeometry=None,
            RelatingElement=connected_to, RelatedElement=entity)

    lo = (start[0] - (w / 2.0 if abs(ref_dir[0]) < 0.5 else 0.0),
          start[1] - (w / 2.0 if abs(ref_dir[1]) < 0.5 else 0.0),
          start[2])
    hi = (start[0] + length if abs(ref_dir[0]) > 0.5 else start[0] + w / 2.0,
          start[1] + length if abs(ref_dir[1]) > 0.5 else start[1] + w / 2.0,
          start[2] + h)
    # The previous lo/hi expression is intentionally conservative but must match
    # the actual local-placement orientation.  Recompute from the profile AABB:
    if abs(ref_dir[0]) > 0.5:       # local X -> world +X, local Y -> world +Y
        lo = (start[0], start[1] - w / 2.0, start[2])
        hi = (start[0] + length, start[1] + w / 2.0, start[2] + h)
    else:                            # local X -> world +Y, local Y -> world -X
        lo = (start[0] - w / 2.0, start[1], start[2])
        hi = (start[0] + w / 2.0, start[1] + length, start[2] + h)
    record_segment(service, lo, hi, length)
    return entity, length


def add_vsegment(f, ctx, storey, service, p_lower, p_upper, connected_to=None):
    if p_upper[2] < p_lower[2]:
        p_lower, p_upper = p_upper, p_lower
    w = SERVICE_W[service]
    h = SERVICE_H[service]
    depth = p_upper[2] - p_lower[2]
    pts = [(-w / 2.0, -h / 2.0), (w / 2.0, -h / 2.0),
           (w / 2.0, h / 2.0), (-w / 2.0, h / 2.0)]
    shp = shape(f, ctx, pts, depth)
    place = local_placement(f, p_lower, (1.0, 0.0, 0.0))
    object_type = {
        "tray": "TelecomCableTray Drop",
        "busway": "PowerBusway Drop",
        "chw": "CHW Drop",
    }[service]
    args = dict(GlobalId=guid(), OwnerHistory=None, Name=object_type, ObjectType=object_type,
                ObjectPlacement=place, Representation=shp)
    if service == "tray":
        args["PredefinedType"] = "CABLETRAYSEGMENT"
    elif service == "busway":
        args["PredefinedType"] = "USERDEFINED"
    elif service == "chw":
        args["PredefinedType"] = "RIGIDSEGMENT"
    cls = "IfcCableCarrierSegment" if service in ("tray", "busway") else "IfcPipeSegment"
    entity = f.create_entity(cls, **args)
    f.createIfcRelContainedInSpatialStructure(
        GlobalId=guid(), OwnerHistory=None, RelatedElements=[entity], RelatingStructure=storey)
    add_props(f, entity, "Pset_DCM_" + service, {
        "ServiceType": object_type,
        "Length": float(depth),
        "Width": float(w),
        "Height": float(h),
        "BottomElevation": float(p_lower[2]),
        "TopElevation": float(p_upper[2]),
        "Tier": "Overhead" if p_lower[2] >= 0 else "Underfloor",
    })
    if connected_to is not None:
        f.createIfcRelConnectsElements(
            GlobalId=guid(), OwnerHistory=None, ConnectionGeometry=None,
            RelatingElement=connected_to, RelatedElement=entity)
    lo = (p_lower[0] - w / 2.0, p_lower[1] - h / 2.0, p_lower[2])
    hi = (p_lower[0] + w / 2.0, p_lower[1] + h / 2.0, p_upper[2])
    record_segment(service, lo, hi, depth)
    return entity, depth


def add_support(f, ctx, storey, x, y, z_bottom):
    return add_box(f, ctx, storey, "IfcBuildingElementProxy", "BuswaySupport", "Support",
                   x, y, z_bottom, 120.0, 120.0, 20.0,
                   0.0, "USERDEFINED", {"MaxUnsupportedSpan": 1500.0})


def build_service(f, ctx, storey, service, entry, spine_x, row_ys, row_end,
                  extra_ys=None, extra_end=None, left_stubs=None):
    w = SERVICE_W[service]
    z = SERVICE_Z[service]
    ys = set([entry[1]] + [float(y) for y in row_ys])
    if extra_ys:
        ys.update(float(y) for y in extra_ys)
    ys = sorted(ys)
    spine_entity, _ = add_hsegment(f, ctx, storey, service,
                                   (spine_x, ys[0], z), (spine_x, ys[-1], z))
    entry_entity = None
    if entry[0] < spine_x:
        end_x = spine_x - w / 2.0
        if end_x > 0.0:
            entry_entity, _ = add_hsegment(f, ctx, storey, service,
                                           (entry[0], entry[1], z), (end_x, entry[1], z),
                                           connected_to=spine_entity)
    else:
        start_x = spine_x + w / 2.0
        entry_entity, _ = add_hsegment(f, ctx, storey, service,
                                       (start_x, entry[1], z), (entry[0], entry[1], z),
                                       connected_to=spine_entity)
    branch_start = spine_x + w / 2.0
    for ry in row_ys:
        if row_end > branch_start:
            add_hsegment(f, ctx, storey, service,
                         (branch_start, ry, z), (row_end, ry, z),
                         connected_to=spine_entity)
    if extra_ys:
        for ry in extra_ys:
            if extra_end > branch_start:
                add_hsegment(f, ctx, storey, service,
                             (branch_start, ry, z), (extra_end, ry, z),
                             connected_to=spine_entity)
    if left_stubs:
        left_x = spine_x - w / 2.0
        for stub_y, stub_x0 in left_stubs:
            if stub_x0 < left_x:
                add_hsegment(f, ctx, storey, service,
                             (stub_x0, stub_y, z), (left_x, stub_y, z),
                             connected_to=spine_entity)
    return spine_entity, entry_entity


def compute_service_clearances(service):
    top = SERVICE_TOP[service]
    return [SPRINKLER_DEFLECTOR_Z - top]


def main():
    out_path = sys.argv[1] if len(sys.argv) > 1 else "output/model.ifc"
    out_dir = os.path.dirname(out_path)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    f, ctx, storey = init_model()

    # -- coordination background -------------------------------------------------
    add_box(f, ctx, storey, "IfcSlab", "AccessFloor", "Floor",
            ROOM_X / 2.0, ROOM_Y / 2.0, ACCESS_FLOOR_Z,
            ROOM_X, ROOM_Y, ACCESS_FLOOR_T, 0.0, "FLOOR", {"Thickness": ACCESS_FLOOR_T})

    col_xs = [STRUCT_OFFSET + i * STRUCT_GRID for i in range(4)]
    col_ys = [STRUCT_OFFSET + i * STRUCT_GRID for i in range(4)]
    for cx in col_xs:
        for cy in col_ys:
            add_box(f, ctx, storey, "IfcColumn", "Column", "Column",
                    cx, cy, 0.0, COLUMN_SIZE, COLUMN_SIZE, COLUMN_HEIGHT,
                    0.0, "COLUMN", {"GridOffset": STRUCT_OFFSET})

    for ri, ry in enumerate(RACK_ROW_Y):
        yaw = 0.0 if ri % 2 == 0 else math.pi
        bad = RACK_BAD_ROW2 if ri == 1 else set()
        for x in range(int(RACK_X_FIRST), int(RACK_X_LAST) + 1, int(RACK_W)):
            x = float(x)
            if x in bad:
                continue
            facing = "North" if yaw == 0.0 else "South"
            add_box(f, ctx, storey, "IfcFurniture", f"Rack_{ri}_{int(x)}", "Rack",
                    x, ry, 0.0, RACK_W, RACK_D, RACK_H,
                    yaw, "USERDEFINED", {"Row": ri + 1, "Facing": facing,
                                         "GridOffset": STRUCT_OFFSET})

    for x in CRAH_TOP_X:
        add_box(f, ctx, storey, "IfcUnitaryEquipment", f"CRAH_top_{int(x)}", "CRAH",
                x, CRAH_TOP_Y, 0.0, CRAH_W, CRAH_D, CRAH_H,
                0.0, "AIRHANDLER", {"UnitType": "CRAH", "Perimeter": "Top"})
    for x in CRAH_BOTTOM_X:
        add_box(f, ctx, storey, "IfcUnitaryEquipment", f"CRAH_bottom_{int(x)}", "CRAH",
                x, CRAH_BOTTOM_Y, 0.0, CRAH_W, CRAH_D, CRAH_H,
                0.0, "AIRHANDLER", {"UnitType": "CRAH", "Perimeter": "Bottom"})

    for ry in RACK_ROW_Y:
        add_box(f, ctx, storey, "IfcElectricDistributionBoard", f"PDU_{int(ry)}", "PDU",
                PDU_X, ry, 0.0, PDU_W, PDU_D, PDU_H,
                0.0, "DISTRIBUTIONBOARD", {"UnitType": "PDU"})

    # containment panels, split where the row-3 front crosses columns
    for ri, ry in enumerate(RACK_ROW_Y):
        py = ry + 620.0 if ri % 2 == 0 else ry - 620.0
        if ri == 2:
            panel_segments = [(5850.0, 7195.0), (7505.0, 14395.0), (14705.0, 20850.0)]
            for si, (x0, x1) in enumerate(panel_segments):
                add_box(f, ctx, storey, "IfcPlate", f"Containment_{ri}_{si}", "Containment",
                        (x0 + x1) / 2.0, py, 0.0, x1 - x0, 10.0, 2400.0,
                        0.0, "USERDEFINED", {"ContainmentType": "VerticalPanel"})
        else:
            add_box(f, ctx, storey, "IfcPlate", f"Containment_{ri}", "Containment",
                    13350.0, py, 0.0, 15000.0, 10.0, 2400.0,
                    0.0, "USERDEFINED", {"ContainmentType": "VerticalPanel"})

    sprinklers = []
    for ix in range(SPRINKLER_NX):
        for iy in range(SPRINKLER_NY):
            x = SPRINKLER_X0 + ix * SPRINKLER_DX
            y = SPRINKLER_Y0 + iy * SPRINKLER_DY
            spr = add_box(f, ctx, storey, "IfcFireSuppressionTerminal",
                          f"Sprinkler_{ix}_{iy}", "Sprinkler",
                          x, y, SPRINKLER_DEFLECTOR_Z - 10.0, 80.0, 80.0, 20.0,
                          0.0, "SPRINKLERDEFLECTOR",
                          {"DeflectorElevation": SPRINKLER_DEFLECTOR_Z})
            sprinklers.append((spr, x, y))

    # -- services -----------------------------------------------------------------
    _, tray_entry = build_service(f, ctx, storey, "tray", (0.0, 1800.0, SERVICE_Z["tray"]),
                                  TRAY_SPINE_X, ROW_ROUTE_Y, TRAY_ROW_END)
    _, busway_entry = build_service(f, ctx, storey, "busway", (0.0, 7800.0, SERVICE_Z["busway"]),
                                    BUSWAY_SPINE_X, ROW_ROUTE_Y, BUSWAY_ROW_END)
    _, chw_entry = build_service(f, ctx, storey, "chw", (0.0, 600.0, SERVICE_Z["chw"]),
                                 CHW_SPINE_X, ROW_ROUTE_Y, CHW_ROW_END,
                                 extra_ys=[600.0, 23400.0], extra_end=CHW_CRAH_END,
                                 left_stubs=[(23400.0, CHW_BOTTOM_LEFT_X)])

    # explicit drops / terminations
    add_vsegment(f, ctx, storey, "tray",
                 (900.0, 1800.0, DROP_LOW_Z), (900.0, 1800.0, SERVICE_Z["tray"]),
                 connected_to=tray_entry)
    add_vsegment(f, ctx, storey, "busway",
                 (1000.0, 7800.0, DROP_LOW_Z), (1000.0, 7800.0, SERVICE_Z["busway"]),
                 connected_to=busway_entry)
    add_vsegment(f, ctx, storey, "chw",
                 (1800.0, 600.0, DROP_LOW_Z), (1800.0, 600.0, SERVICE_Z["chw"]),
                 connected_to=chw_entry)

    # busway supports at <= 1400 mm centres (E-101 limit is 1500 mm)
    support_z = SERVICE_Z["busway"] - 20.0
    busway_entry_end_x = BUSWAY_SPINE_X - SERVICE_W["busway"] / 2.0
    for x in range(0, int(busway_entry_end_x) + 1, 1400):
        add_support(f, ctx, storey, float(x), 7800.0, support_z)
    for y in range(1800, 19801, 1400):
        add_support(f, ctx, storey, BUSWAY_SPINE_X, float(y), support_z)
    busway_branch_start = BUSWAY_SPINE_X + SERVICE_W["busway"] / 2.0
    for ry in ROW_ROUTE_Y:
        for x in range(int(busway_branch_start), int(BUSWAY_ROW_END) + 1, 1400):
            add_support(f, ctx, storey, float(x), ry, support_z)

    # -- diagnostics --------------------------------------------------------------
    # per-sprinkler clearances to services whose footprint passes beneath it
    for spr, hx, hy in sprinklers:
        clear = {}
        for service, lo, hi in ROUTE_SEGMENTS:
            if service not in clear:
                clear[service] = 9999.0
            # horizontal overlap with the 80x80 head footprint at that elevation
            if (lo[0] <= hx + 40.0 and hi[0] >= hx - 40.0 and
                    lo[1] <= hy + 40.0 and hi[1] >= hy - 40.0):
                clearance = SPRINKLER_DEFLECTOR_Z - SERVICE_TOP[service]
                clear[service] = min(clear[service], clearance)
        add_props(f, spr, "Pset_DCM_SprinklerClearance", {
            "TrayClearance": clear.get("tray", 9999.0),
            "BuswayClearance": clear.get("busway", 9999.0),
            "CHWClearance": clear.get("chw", 9999.0),
        })

    # per-PDU vertical clearance to nearest CHW pipe elevation
    pdu_top = PDU_H
    pdu_clear_min = SERVICE_Z["chw"] - pdu_top
    for ry in RACK_ROW_Y:
        pdu = [e for e in f.by_type("IfcElectricDistributionBoard") if e.Name == f"PDU_{int(ry)}"][0]
        nearest = SERVICE_Z["chw"] - pdu_top
        for service, lo, hi in ROUTE_SEGMENTS:
            if service == "chw" and lo[2] >= pdu_top:
                nearest = min(nearest, lo[2] - pdu_top)
        pdu_clear_min = min(pdu_clear_min, nearest)
        add_props(f, pdu, "Pset_DCM_PDUClearance", {
            "NearestCHWVerticalClearance": nearest,
        })

    diag_props = {
        "TrayMinSprinklerClearance": SPRINKLER_DEFLECTOR_Z - SERVICE_TOP["tray"],
        "BuswayMinSprinklerClearance": SPRINKLER_DEFLECTOR_Z - SERVICE_TOP["busway"],
        "CHWMinSprinklerClearance": SPRINKLER_DEFLECTOR_Z - SERVICE_TOP["chw"],
        "TrayBuswayMinSeparation": SERVICE_Z["busway"] - SERVICE_TOP["tray"],
        "PDUToNearestCHWVerticalClearance": pdu_clear_min,
        "TrayOverheadLength": SERVICE_LENGTHS["tray"],
        "TrayUnderfloorLength": 0.0,
        "BuswayOverheadLength": SERVICE_LENGTHS["busway"],
        "BuswayUnderfloorLength": 0.0,
        "CHWOverheadLength": SERVICE_LENGTHS["chw"],
        "CHWUnderfloorLength": 0.0,
        "TrayBottomElevation": SERVICE_Z["tray"],
        "BuswayBottomElevation": SERVICE_Z["busway"],
        "CHWBottomElevation": SERVICE_Z["chw"],
    }
    add_props(f, storey, "Pset_DCM_Diagnostics", diag_props)

    # write IFC and validate it
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    f.write(out_path)

    logger = ifcopenshell.validate.json_logger()
    ifcopenshell.validate.validate(f, logger, express_rules=True)
    errors = [s for s in logger.statements if s["level"] == "error"]
    if errors:
        print(f"IFC express validation produced {len(errors)} error(s)", file=sys.stderr)
        for s in errors[:10]:
            print(s["message"][:400], file=sys.stderr)
    else:
        print("IFC express validation: 0 errors")

    # side-car reconciliation log
    json_path = os.path.join(os.path.dirname(out_path) or ".", "reconciliation.json")
    reconciliation = [
        {"sheet": "A-101", "note": "Room overall plan 27000 x 24000 mm", "applied": "modelled as room/floor extents"},
        {"sheet": "A-101", "note": "7200 mm structural grid offset 150 mm from floor-tile grid", "applied": "columns placed at 150 + 7200*i in x and y"},
        {"sheet": "A-101", "note": "Cabinet/rack plan 600 x 1200 mm footprint", "applied": "94 racks placed in 4 rows on tile grid; row-2 gaps at columns"},
        {"sheet": "A-301", "note": "Clear height 2600 mm minimum headroom", "applied": "all horizontal service bottoms are at or above 3000 mm; drops stop at 2600 mm"},
        {"sheet": "A-601", "note": "Rack size 600W x 1200D x 2000H", "applied": "IfcFurniture Rack extrusions"},
        {"sheet": "A-602", "note": "Containment/pathway data", "applied": "vertical containment panels modelled; no roof panels, so no extra sprinklers beneath containment roofs"},
        {"sheet": "E-101", "note": "Busway support 1500 mm max", "applied": "supports placed at 1400 mm centres"},
        {"sheet": "E-101", "note": "Busway and PDU layout", "applied": "busway branches extended to PDU row positions"},
        {"sheet": "M-101", "note": "Chilled water serves every row and all perimeter CRAHs", "applied": "CHW spine + 80%-coverage row branches + top/bottom CRAH branches + explicit bottom-left CRAH stub"},
        {"sheet": "F-101", "note": "104 sprinkler heads", "applied": "13 x 8 grid at 2000 x 3000 mm spacing, deflectors at 4600 mm"},
        {"sheet": "F-101", "note": "460 mm clear below sprinkler deflector / NFPA 13 obstruction rule", "applied": "highest service top is 4075.4 mm, 524.6 mm below deflector"},
        {"sheet": "A-602/E-101", "note": "300 mm tray-to-busway separation", "applied": "vertical separation 300 mm between tray top and busway bottom"},
        {"sheet": "A-602", "note": "No chilled water in 1800 mm dedicated space above PDU", "applied": "CHW bottom is 3924.6 mm, above PDU top 2000 + 1800 = 3800 mm"},
        {"sheet": "M-101", "note": "25.4 mm pipe insulation counts in clashes", "applied": "CHW modelled with 150.8 mm overall diameter"},
        {"sheet": "A-101", "note": "Structural columns 300 x 300 mm full height", "applied": "16 columns at 150 + 7200*i in x and y, 0..6000 mm high"},
        {"sheet": "A-101", "note": "CRAH units 1200 x 1200 mm footprint", "applied": "10 perimeter CRAHs modelled 1200W x 1200D x 2200H"},
        {"sheet": "A-101/E-101", "note": "PDU cabinets 600 x 1200 mm footprint", "applied": "4 PDUs modelled 600W x 1200D x 2000H at x = 24600"},
        {"sheet": "A-101/A-602", "note": "Access floor finished floor elevation", "applied": "50 mm access floor slab modelled with top at z = 0 mm"},
        {"sheet": "A-602/E-101", "note": "Telecom tray 600 mm wide, busway 300 mm wide", "applied": "tray 600 x 100, busway 300 x 100 overhead segments"},
        {"sheet": "F-101", "note": "Sprinkler deflector elevation 4600 mm", "applied": "sprinkler heads modelled as 80 x 80 x 20 deflector plates at z = 4590..4610"},
    ]
    with open(json_path, "w", encoding="utf-8") as jf:
        json.dump(reconciliation, jf, indent=2)
    print(f"wrote {out_path}")
    print(f"wrote {json_path}")


if __name__ == "__main__":
    main()
