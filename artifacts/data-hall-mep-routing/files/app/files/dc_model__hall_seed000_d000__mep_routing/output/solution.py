#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
dc_model hall_seed000_d000 -- coordinated overhead MEP model for DATA HALL 1
===========================================================================

Builds the coordinated IFC4 model of the data hall described by the seven
drawing sheets in ``input/``.  Everything read off the drawings is baked in
below as literals (the script never opens the PNGs).

Drawing reconciliation (also written to ``reconciliation.json`` next to the IFC)

  A-101  equipment plan
         * room 27.0 x 21.0 m, origin at the interior south-west corner,
           "DATA HALL 1", 600 x 600 ceiling / floor grid, project north up.
         * six cabinet rows A..F (south -> north), each split in two blocks by
           a cross aisle that ends at x = 11400 (1400 .. 1800 wide, measured
           off the drawing and confirmed by the A-601 tile addresses).
         * row bays: 119 x C1 (600 x 1200) + 9 x N1 (800 x 1200) = 128 racks,
           3 x CU (600 x 1200 in-row CRAH) per row = 18.
         * east block of every row starts at x = 11400, so the cross aisle
           is 1400 .. 1800 wide; row ends per the A-601 FIRST/LAST TILE.
         * alternating hot / cold aisles: rows A, C, E face south,
           rows B, D, F face north.
         * 4 x perimeter CRAH (1200 x 900) against the south wall, facing north.
         * 6 x PDU (762 x 813) in the east aisle, PDU-01..PDU-06.
         * 6 structural columns (600 x 600) on the 8.4 / 16.8 / 25.2 m grid.
  A-301  building section
         * FFL 0.000, 900 raised floor, 35 access-floor panel (top = FFL,
           underside -0.035), TOFS -0.900, SOFFIT +3.600 = 3600 clear.
         * the section callout carries the elevations used below.
  A-601  cabinet schedule
         * C1 600 x 1200 x 2000, N1 800 x 1200 x 2000, CU 600 x 1200 x 2000,
           PDU 762 x 813 x 1959; counts 128 racks / 18 in-row CRAHs / 6 PDUs.
  A-602  containment / pathway / construction data
         * containment roofs (2 panels per cold aisle, 1400 wide = 1200
           aisle + 100 overhang each side, 55.5 thick, underside +2.000),
           4 end doors per aisle (60 thick, 1200 wide, 2055.5 high).
         * overhead pathway zone 2600 .. 3115, clear height 3115.
         * under-floor plenum 865 (slab top -900 to panel underside -35),
           nothing under the floor above z = -55 (20 clear under the panel).
         * telecom tray 683 x 127, power busway 128 x 147 (support at 1500
           max), CHW pipe DN100 OD 114.3 + 25 mm insulation -> the ASTM C585
           jacket size, 168.3 outside diameter over insulation.
  M-101  chilled water
         * CHW supply + return entry through the west wall at y ~ 10.0 m.
         * CHW serves every CRAH including the four perimeter units.
         * note 4: DN100, bare OD 114.3, 25 mm insulation, 168.3 outside
           diameter over insulation = the diameter that must be coordinated.
         * note 5: nothing in the 1800 mm dedicated space above a PDU.
  E-101  busway & PDU
         * busway feed + telecom riser entry through the west wall, y ~ 10.0 m.
         * busway serves every rack row, PDUs in the east aisle.
  F-101  sprinkler grid
         * wet pipe, deflector +3574.6 (25.4 below the +3600 soffit, A-301)
           ceiling heads on a 3.0 m grid: 63 heads (9 x 7) at
           X 1500 + 3000 i, Y 1500 + 3000 j.  A head that falls in a 1500 mm
           column keep-out square is relocated to the nearest clear tile
           (two heads: (16500, 16500) -> (15900, 16500) and
           (25500, 16500) -> (26100, 16500)), never omitted.
         * 16 heads beneath the contained cold aisles (8 per aisle, deflector
           +1890, 110 below the +2000 roof soffit per A-301 detail 2) because
           the containment roof is an obstruction wider than 1200 mm.
         * 460 mm minimum clearance below a deflector, NFPA 13 450 mm rule,
           heads required beneath runs wider than 1200 mm, no heads under the
           access floor.

Routing strategy
----------------
* Everything overhead stays inside the 2600 .. 3115 mm pathway zone so the
  2600 mm clear height is never violated:
      CHW pipe   z 2605.0 .. 2773.3   (168.3 outside diameter over the
                                       insulation, lowest tier)
      cable tray z 2850.0 .. 2977.0   (683 x 127, 76.7 mm above the pipe)
  The two tiers cross freely; the highest solid top (2977) leaves 597.6 mm to
  the +3574.6 ceiling deflectors (> 460 mm required).
* The 300 mm tray / busway separation rule plus the 515 mm tall pathway zone
  (127 + 147 + 300 = 574 > 515) make it impossible to keep both in the band
  while they cross.  The power busway is therefore routed in the under-floor
  plenum (z -800 .. -653: 253 mm above the slab top, 618 mm below the panel
  underside), giving ~3.4 m of vertical tray / busway separation everywhere.
* Each service is a comb: west-wall entry -> north-south trunk in the west
  strip -> three east-west headers on the hot-aisle centre lines
  (y = 4500, 9900, 15300) running to x = 17500.  Every header serves the two
  flanking rows at exactly 1500 mm from the row axis (< 2500 mm tolerance)
  over 96 .. 100 % of the row length.
* CHW gets an extra perimeter branch at y = 450 (z 2605 .. 2773.3) reaching
  all four south wall CRAHs; the trunk also passes over CRAH-P01.
* No CHW segment passes over a PDU footprint, so the 1800 mm dedicated
  electrical space above every PDU (z 1959 .. 3759) is free of chilled water.

Placement convention
--------------------
Project length unit is millimetre.  Placements are built as 4x4 matrices in
metres (ifcopenshell API, is_si=True), so the file stores millimetre
translations.  Profiles are 2D (IfcRectangleProfileDef / IfcCircleProfileDef)
and every solid is a swept extrusion along the element's local +Z.  A facing
rotation turns the element about its footprint centre.  Local +Y is the front
of a rack / CRAH / PDU (rotation 0 deg = facing north, 180 deg = facing south).
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import sys

import numpy as np

import ifcopenshell
import ifcopenshell.api
import ifcopenshell.guid

# ---------------------------------------------------------------------------
# 1.  DRAWING DATA (all literals, millimetres unless noted)
# ---------------------------------------------------------------------------

PROJECT_NAME = "MERIDIAN DATA CENTER PHASE 1 - DATA HALL 1"
PROJECT_NO = "MDC-2026-014"

# --- A-101 / A-301 room shell ---------------------------------------------
ROOM_X = 27000.0          # interior length, X (west -> east)
ROOM_Y = 21000.0          # interior depth,  Y (south -> north)
GRID = 600.0              # ceiling / floor module
FFL = 0.0                 # finished floor level
SOFFIT = 3600.0           # A-301 "SOFFIT +3600 / 3600 CLEAR"
CLEAR_HEIGHT = 3600.0
MIN_HEADROOM = 2600.0     # A-602 overhead pathway zone 2600 .. 3115
PATHWAY_ZONE_BOTTOM = 2600.0
PATHWAY_ZONE_TOP = 3115.0
RAISED_FLOOR_H = 900.0    # A-301 "900 RAISED FLOOR"
PANEL_THK = 35.0          # A-301 "35 PANEL"
PANEL_TOP = 0.0
PANEL_UNDERSIDE = PANEL_TOP - PANEL_THK          # -35
SLAB_TOP = -900.0         # A-301 "TOFS -0.900"
CLEAR_UNDER_PANEL = 20.0   # A-301 detail 2 "20 CLEAR UNDER PANEL"
SLAB_THK = 150.0
SLAB_BOTTOM = SLAB_TOP - SLAB_THK                # -1050
CEILING_THK = 150.0

SERVICE_ENTRY_Y = 10000.0  # M-101 / E-101 entry marker on the west wall

# --- A-101 columns ---------------------------------------------------------
COLUMN_SIZE = 600.0
COLUMN_CENTRES = [(8400.0, 8400.0), (16800.0, 8400.0), (25200.0, 8400.0),
                  (8400.0, 16800.0), (16800.0, 16800.0), (25200.0, 16800.0)]

# --- A-101 / A-601 cabinet rows -------------------------------------------
ROW_NAMES = ["A", "B", "C", "D", "E", "F"]
ROW_Y0 = {"A": 2400.0, "B": 5400.0, "C": 7800.0,
          "D": 10800.0, "E": 13200.0, "F": 16200.0}
ROW_DEPTH = 1200.0                      # C1 / N1 / in-row CRAH depth
ROW_FACING = {"A": "SOUTH", "B": "NORTH", "C": "SOUTH",
              "D": "NORTH", "E": "SOUTH", "F": "NORTH"}
ROW_X0 = 1800.0                         # first rack / CRAH west face
CROSS_AISLE_X0 = 9800.0                 # 1.6 m cross aisle
CROSS_AISLE_X1 = 11400.0

C1 = (600.0, 1200.0, 2000.0)            # w, d, h   (A-601)
N1 = (800.0, 1200.0, 2000.0)
CU = (600.0, 1200.0, 2000.0)
RACK_POWER = {"C": 5.0, "N": 5.5}       # kW (A-601), C = C1, N = N1

# bay sequence per row, west -> east.  ("C", n) n x C1, ("N", n) n x N1,
# ("CU", 1) in-row CRAH, ("CA", 0) cross aisle to x = 11400,
# ("SP", 1) spare floor tile (600, empty), ("G", mm) empty gap.
ROW_BAYS = {
    "A": [("C", 4), ("CU", 1), ("C", 3), ("N", 1), ("C", 3), ("CU", 1),
          ("CA", 0), ("C", 6), ("SP", 1), ("CU", 1), ("C", 5)],
    "B": [("C", 4), ("CU", 1), ("C", 5), ("N", 2), ("CU", 1),
          ("CA", 0), ("C", 7), ("SP", 1), ("CU", 1), ("C", 5)],
    "C": [("C", 3), ("CU", 1), ("C", 6), ("G", 1200), ("CU", 1),
          ("CA", 0), ("N", 1), ("C", 4), ("CU", 1), ("SP", 1), ("C", 1),
          ("G", 1200), ("C", 3)],
    "D": [("C", 4), ("CU", 1), ("C", 3), ("N", 2), ("C", 2), ("CU", 1),
          ("CA", 0), ("C", 7), ("SP", 1), ("CU", 1), ("C", 5)],
    "E": [("C", 4), ("CU", 1), ("C", 5), ("N", 1), ("C", 1), ("CU", 1),
          ("CA", 0), ("C", 6), ("SP", 1), ("CU", 1), ("C", 5)],
    "F": [("C", 4), ("CU", 1), ("C", 5), ("G", 1200), ("CU", 1),
          ("CA", 0), ("N", 2), ("C", 5), ("SP", 1), ("G", 600), ("CU", 1),
          ("C", 4)],
}

# --- A-101 perimeter CRAHs and PDUs ---------------------------------------
PERIM_CRAH = (1200.0, 900.0, 2000.0)    # w (X), d (Y), h
PERIM_CRAH_X = [600.0, 9000.0, 16800.0, 25200.0]   # west faces
PERIM_CRAH_Y = 0.0
PDU = (762.0, 813.0, 1959.0)            # w (X), d (Y), h   (A-601 PDU sched.)
# six units in the east aisle (A-101), footprint centres measured off the
# plan and nudged so that the south-west corner stands in the tile named by
# the A-601 PDU schedule (PDU-01 AJ05 ... PDU-06 AK28).
PDU_CENTRES = [(21400.0, 2806.5), (21981.0, 6125.0), (21547.0, 8206.5),
               (21981.0, 11489.5), (21394.5, 13606.5), (22383.5, 16891.5)]
# tag, served row, tile, facing, rating (A-601 POWER DISTRIBUTION UNIT SCHED.)
PDU_SCHEDULE = [
    ("PDU-01", "A", "AJ05", "SOUTH", 225.0),
    ("PDU-02", "B", "AK10", "NORTH", 225.0),
    ("PDU-03", "C", "AJ14", "SOUTH", 225.0),
    ("PDU-04", "D", "AK19", "NORTH", 225.0),
    ("PDU-05", "E", "AJ23", "SOUTH", 225.0),
    ("PDU-06", "F", "AK28", "NORTH", 225.0),
]
PDU_TAGS = [p[0] for p in PDU_SCHEDULE]
PDU_FACING = {p[0]: p[3] for p in PDU_SCHEDULE}
PDU_WORKING_SPACE = 900.0               # A-601 "900 FRONT" clear working space
PDU_DEDICATED_SPACE_H = 1800.0          # dedicated electrical space above PDU

# --- A-602 containment -----------------------------------------------------
CONT_ROOF_THK = 55.5
CONT_ROOF_UNDERSIDE = 2000.0
CONT_ROOF_TOP = CONT_ROOF_UNDERSIDE + CONT_ROOF_THK      # 2055.5
CONT_ROOF_WIDTH = 1400.0                # A-602 schedule "ROOF WIDTH 1400"
CONT_ROOF_OVERHANG = (CONT_ROOF_WIDTH - 1200.0) / 2.0    # 100 onto each row
CONT_DOOR_THK = 60.0
CONT_DOOR_H = 2055.5
# aisle clear width 1200 between the row fronts; the roof panel is 1400 wide
# (A-602 note 3: roof width = aisle width + the overhang onto the cabinet tops)
CONT_AISLES = {"BC": {"y0": 6600.0, "y1": 7800.0},
               "DE": {"y0": 12000.0, "y1": 13200.0}}
CONT_ROOF_X = [(1800.0, 10200.0), (11400.0, 19800.0)]
# door x ranges: immediately outside each roof panel end so the door leaf and
# the roof panel do not overlap
CONT_DOOR_X = [(1740.0, 1800.0), (10200.0, 10260.0),
               (11340.0, 11400.0), (19800.0, 19860.0)]

# --- F-101 sprinkler -------------------------------------------------------
# A-301 partial section: "SPRINKLER DEFLECTOR PLANE, 25.4 BELOW SOFFIT"
SPRINKLER_DEFLECTOR = 3574.6            # ceiling heads (3600 - 25.4)
SPRINKLER_DEFLECTOR_LOW = 1890.0        # heads under the containment roofs
SPRINKLER_SIZE = 76.0                   # 3" escutcheon / deflector plate
SPRINKLER_MIN_CLEAR = 460.0             # 460 MIN CLEAR BELOW DEFLECTOR
SPRINKLER_OBSTRUCTION_RULE = 450.0      # NFPA 13 within 450 below a deflector
SPRINKLER_PITCH = 3000.0
# F-101 note 3 + detail 2: a head interrupted by structure is relocated to the
# nearest clear tile, never omitted.  The column keep-out square is 1500 mm
# (750 each side of the column axis).
SPRINKLER_KEEPOUT = 1500.0
SPRINKLER_KEEPOUT_HALF = SPRINKLER_KEEPOUT / 2.0
SPRINKLER_CEIL_X = [1500.0 + SPRINKLER_PITCH * i for i in range(9)]
SPRINKLER_CEIL_Y = [1500.0 + SPRINKLER_PITCH * j for j in range(7)]
SPRINKLER_LOW_X = [2320.0, 4780.0, 7255.0, 9710.0,
                   11920.0, 14375.0, 16850.0, 19305.0]
SPRINKLER_LOW_Y = {"BC": 7200.0, "DE": 12600.0}

# --- A-602 service cross sections -----------------------------------------
TRAY_W, TRAY_H = 683.0, 127.0           # telecom cable tray 683 x 127
BUSWAY_W, BUSWAY_H = 128.0, 147.0       # power busway 128 x 147
CHW_OD = 114.3                          # M-101 note 4: DN100 bare OD 114.3
CHW_JACKET = 25.4                       # A-602 "INSULATE 25 MIN"
# M-101 note 4: the jacket is taken to the next ASTM C585 size, so the
# outside diameter over insulation is 168.3 mm -- that is what is coordinated.
CHW_INSULATED_OD = 168.3
CHW_R = CHW_INSULATED_OD / 2.0                      # 84.15
TRAY_BUSWAY_SEP = 300.0

# --- route elevations and plan geometry ------------------------------------
CHW_Z0 = 2605.0
CHW_Z1 = CHW_Z0 + CHW_INSULATED_OD                  # 2773.3
TRAY_Z0 = 2850.0
TRAY_Z1 = TRAY_Z0 + TRAY_H                          # 2977.0
BUSWAY_Z0 = -800.0
BUSWAY_Z1 = BUSWAY_Z0 + BUSWAY_H                    # -653.0

TRAY_TRUNK_X = 500.0
CHW_TRUNK_X = 1000.0
BUSWAY_TRUNK_X = 700.0
HEADER_Y = [4500.0, 9900.0, 15300.0]     # hot aisle centre lines
HEADER_X_END = 17500.0                   # east end of every header
CHW_PERIMETER_Y = 450.0
CHW_PERIMETER_X_END = 24800.0

# ---------------------------------------------------------------------------
# 2.  IFC HELPERS
# ---------------------------------------------------------------------------

M = 1000.0      # mm per metre (placement matrices are built in metres)


class _Logger:
    """Minimal collector for ifcopenshell.validate."""

    def __init__(self):
        self.statements = []

    def log(self, level, message, *args):
        self.statements.append((level, message % args if args else message))

    def __getattr__(self, level):
        return lambda message, *args: self.log(level, message, *args)

    def set_state(self, *a, **k):                 # pragma: no cover
        pass


def _guid(key: str) -> str:
    """Deterministic IFC GlobalId derived from a stable key string."""
    return ifcopenshell.guid.compress(hashlib.md5(key.encode("utf-8")).hexdigest())


def _create_entity(f, ifc_class, name, predefined_type, key):
    """Create an entity with a deterministic GlobalId (derived from `key`)."""
    el = ifcopenshell.api.run("root.create_entity", f, ifc_class=ifc_class,
                              predefined_type=predefined_type, name=name)
    el.GlobalId = _guid(key)
    return el


def _rect_profile(f, dx: float, dy: float):
    """2D rectangle profile centred on the local origin."""
    pos = f.create_entity(
        "IfcAxis2Placement2D",
        Location=f.create_entity("IfcCartesianPoint", Coordinates=(0.0, 0.0)),
        RefDirection=None)
    return f.create_entity("IfcRectangleProfileDef", ProfileType="AREA",
                           Position=pos, XDim=float(dx), YDim=float(dy))


def _circle_profile(f, d: float):
    """2D circle profile centred on the local origin."""
    pos = f.create_entity(
        "IfcAxis2Placement2D",
        Location=f.create_entity("IfcCartesianPoint", Coordinates=(0.0, 0.0)),
        RefDirection=None)
    return f.create_entity("IfcCircleProfileDef", ProfileType="AREA",
                           Position=pos, Radius=float(d) / 2.0)


def _extruded_shape(f, ctx, profile, depth: float):
    solid = f.create_entity(
        "IfcExtrudedAreaSolid",
        SweptArea=profile,
        Position=f.create_entity(
            "IfcAxis2Placement3D",
            Location=f.create_entity("IfcCartesianPoint",
                                     Coordinates=(0.0, 0.0, 0.0)),
            Axis=f.create_entity("IfcDirection", DirectionRatios=(0.0, 0.0, 1.0)),
            RefDirection=f.create_entity("IfcDirection",
                                         DirectionRatios=(1.0, 0.0, 0.0))),
        ExtrudedDirection=f.create_entity("IfcDirection",
                                          DirectionRatios=(0.0, 0.0, 1.0)),
        Depth=float(depth))
    rep = f.create_entity("IfcShapeRepresentation",
                          ContextOfItems=ctx,
                          RepresentationIdentifier="Body",
                          RepresentationType="SweptSolid",
                          Items=[solid])
    return f.create_entity("IfcProductDefinitionShape", Name=None,
                           Description=None, Representations=[rep])


def _place(f, product, origin_mm, basis):
    """Place an element from a 3x3 basis (columns = local axes in world) and a
    translation in millimetres.  The 4x4 matrix handed to the ifcopenshell API
    is in metres (SI)."""
    mat = np.eye(4)
    mat[:3, :3] = np.asarray(basis, dtype=float).reshape(3, 3)
    mat[0, 3] = origin_mm[0] / M
    mat[1, 3] = origin_mm[1] / M
    mat[2, 3] = origin_mm[2] / M
    ifcopenshell.api.run("geometry.edit_object_placement", f,
                         product=product, matrix=mat, is_si=True)


def _rz(deg: float):
    th = math.radians(deg)
    c, s = math.cos(th), math.sin(th)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def _pset(f, product, name: str, props: dict):
    ps = ifcopenshell.api.run("pset.add_pset", f, product=product, name=name)
    # deterministic GlobalId for the property set (keyed on the product)
    ps.GlobalId = _guid("pset|%s|%s" % (product.GlobalId, name))
    clean = {}
    for k, v in props.items():
        if v is None:
            continue
        if isinstance(v, (np.floating, np.integer, np.bool_)):
            v = v.item()
        if isinstance(v, float):
            v = round(v, 4)
        clean[str(k)] = v
    ifcopenshell.api.run("pset.edit_pset", f, pset=ps, properties=clean)
    return ps


class Model:
    """IFC file, spatial structure and the element / clash bookkeeping."""

    def __init__(self):
        self.f = ifcopenshell.api.run("project.create_file", version="IFC4")
        self.elements = []          # records incl. world AABB for verification
        self._init_project()

    # -- project / spatial structure ---------------------------------------
    def _init_project(self):
        f = self.f
        self.project = _create_entity(f, "IfcProject", PROJECT_NAME, None,
                                      "project")
        self.project.LongName = PROJECT_NAME
        self.project.Description = (
            "Coordinated overhead MEP model - data hall, 128 cabinets, "
            "telecom cable tray / power busway / chilled water. "
            "Project no. %s. Units: millimetre." % PROJECT_NO)
        self.project.Phase = "Coordination (pre-construction)"

        units = [
            f.create_entity("IfcSIUnit", UnitType="LENGTHUNIT",
                            Prefix="MILLI", Name="METRE"),
            f.create_entity("IfcSIUnit", UnitType="AREAUNIT", Name="SQUARE_METRE"),
            f.create_entity("IfcSIUnit", UnitType="VOLUMEUNIT", Name="CUBIC_METRE"),
            f.create_entity("IfcSIUnit", UnitType="PLANEANGLEUNIT", Name="RADIAN"),
        ]
        self.project.UnitsInContext = f.create_entity("IfcUnitAssignment",
                                                      Units=units)

        self.model_ctx = ifcopenshell.api.run("context.add_context", f,
                                              context_type="Model")
        self.body_ctx = ifcopenshell.api.run(
            "context.add_context", f, context_type="Model",
            context_identifier="Body", target_view="MODEL_VIEW",
            parent=self.model_ctx)

        self.site = _create_entity(f, "IfcSite",
                                   "MERIDIAN CAMPUS - BUILDING 1", None, "site")
        self.building = _create_entity(f, "IfcBuilding", "BUILDING 1", None,
                                       "building")
        self.storey = _create_entity(f, "IfcBuildingStorey", "DATA HALL 1",
                                     None, "storey")
        self.storey.Description = ("Data hall floor: FFL 0.000, soffit +3600, "
                                   "900 raised floor, 128 cabinet positions")
        self.storey.Elevation = 0.0

        ifcopenshell.api.run("aggregate.assign_object", f, products=[self.site],
                             relating_object=self.project)
        ifcopenshell.api.run("aggregate.assign_object", f,
                             products=[self.building], relating_object=self.site)
        ifcopenshell.api.run("aggregate.assign_object", f,
                             products=[self.storey],
                             relating_object=self.building)
        for prod in (self.site, self.building, self.storey):
            ifcopenshell.api.run("geometry.edit_object_placement", f,
                                 product=prod, matrix=np.eye(4), is_si=True)

        _pset(f, self.storey, "Pset_DCM_Room", {
            "DCM_Room": "DATA HALL 1",
            "DCM_SourceSheet": "A-101; A-301; A-602",
            "RoomLength": ROOM_X, "RoomWidth": ROOM_Y,
            "GridModule": GRID, "FinishedFloorLevel": FFL,
            "SoffitElevation": SOFFIT, "ClearHeight": CLEAR_HEIGHT,
            "MinHeadroom": MIN_HEADROOM,
            "OverheadPathwayZoneBottom": PATHWAY_ZONE_BOTTOM,
            "OverheadPathwayZoneTop": PATHWAY_ZONE_TOP,
            "RaisedFloorHeight": RAISED_FLOOR_H,
            "FloorPanelThickness": PANEL_THK,
            "FloorPanelUnderside": PANEL_UNDERSIDE,
            "SlabTop": SLAB_TOP,
            # A-301 detail 2: "865 PLENUM" between the panel underside (-35)
            # and the slab top (-900); "20 CLEAR UNDER PANEL" per TIA-942-B
            # 8.6.2 -> nothing under the floor above z = -55.
            "UnderFloorPlenumDepth": PANEL_UNDERSIDE - SLAB_TOP,
            "ClearUnderFloorPanel": CLEAR_UNDER_PANEL,
            "UnderFloorPathwayCeiling": PANEL_UNDERSIDE - CLEAR_UNDER_PANEL,
            "OverheadUnderFloorBothPermitted": True,
            "SprinklerDeflectorCeiling": SPRINKLER_DEFLECTOR,
            "SprinklerMinClearance": SPRINKLER_MIN_CLEAR,
            "SprinklerObstructionRule": SPRINKLER_OBSTRUCTION_RULE,
            "TelecomTraySize": "683x127",
            "PowerBuswaySize": "128x147",
            "ChilledWaterPipeOD": CHW_OD,
            "ChilledWaterInsulation": CHW_JACKET,
            "ChilledWaterInsulatedOD": round(CHW_INSULATED_OD, 2),
            "TrayBuswayMinSeparation": TRAY_BUSWAY_SEP,
            "PduDedicatedSpaceHeight": PDU_DEDICATED_SPACE_H,
            "CabinetCount": 128, "RowCount": 6,
            "ServiceEntryY": SERVICE_ENTRY_Y,
        })

    # -- element factory ----------------------------------------------------
    def add(self, key, ifc_class, name, object_type, predefined_type,
            origin, basis, pdims, depth, profile="rect", description=None,
            psets=None, meta=None, world_box=None):
        """Add one element.

        origin  : world translation of the local origin (mm)
        basis   : 3x3, columns are the local X / Y / Z axes in world coords
        pdims   : (XDim, YDim) of the 2D profile, or (diameter, None)
        depth   : extrusion depth along local +Z (mm)
        world_box : optional explicit world AABB (x0,x1,y0,y1,z0,z1)
        """
        f = self.f
        el = _create_entity(f, ifc_class, name, predefined_type,
                            "dc:%s" % key)
        if object_type:
            el.ObjectType = object_type
        if description:
            el.Description = description
        el.Tag = name
        ifcopenshell.api.run("spatial.assign_container", f, products=[el],
                             relating_structure=self.storey)
        if profile == "circle":
            prof = _circle_profile(f, pdims[0])
        else:
            prof = _rect_profile(f, pdims[0], pdims[1])
        el.Representation = _extruded_shape(f, self.body_ctx, prof, depth)
        _place(f, el, origin, basis)
        for pname, props in (psets or {}).items():
            _pset(f, el, pname, props)

        box = world_box if world_box is not None else _aabb(origin, basis,
                                                            pdims, depth,
                                                            profile)
        self.elements.append({"key": key, "guid": el.GlobalId,
                              "ifc_class": ifc_class, "name": name,
                              "object_type": object_type, "box": box,
                              "meta": meta or {}})
        return el

    def write(self, path):
        self.f.write(path)


def _aabb(origin, basis, pdims, depth, profile):
    """World axis aligned bounding box of an extruded profile element."""
    b = np.asarray(basis, dtype=float).reshape(3, 3)
    if profile == "circle":
        hx = hy = pdims[0] / 2.0
    else:
        hx, hy = pdims[0] / 2.0, pdims[1] / 2.0
    corners = []
    for sx in (-hx, hx):
        for sy in (-hy, hy):
            for sz in (0.0, depth):
                corners.append(np.asarray(origin, float) + b @ np.array([sx, sy, sz]))
    c = np.array(corners)
    return (c[:, 0].min(), c[:, 0].max(), c[:, 1].min(), c[:, 1].max(),
            c[:, 2].min(), c[:, 2].max())


def _axis_basis(axis: str):
    """Basis for a route segment extruded along a world axis.

    Returns (basis, (pdx, pdy)) where pdx spans the first cross-section
    dimension and pdy the second (see the docstrings of the route builders).
    """
    if axis == "X":       # local Z -> world X ; local X -> world Y ; local Y -> world Z
        return np.array([[0.0, 0.0, 1.0],
                         [1.0, 0.0, 0.0],
                         [0.0, 1.0, 0.0]])
    if axis == "Y":       # local Z -> world Y ; local X -> world X ; local Y -> world -Z
        return np.array([[1.0, 0.0, 0.0],
                         [0.0, 0.0, 1.0],
                         [0.0, -1.0, 0.0]])
    return np.eye(3)      # local Z -> world Z


# ---------------------------------------------------------------------------
# 3.  BACKGROUND MODEL
# ---------------------------------------------------------------------------

def _box_element(m: Model, key, ifc_class, name, object_type, predefined_type,
                 box, rot_deg=0.0, description=None, psets=None, meta=None):
    """Axis aligned box element rotated about its footprint centre."""
    x0, x1, y0, y1, z0, z1 = box
    origin = ((x0 + x1) / 2.0, (y0 + y1) / 2.0, z0)
    basis = _rz(rot_deg)
    # background elements are rotated 0 or 180 deg about Z, so the world AABB
    # is the box itself
    return m.add(key, ifc_class, name, object_type, predefined_type,
                 origin=origin, basis=basis,
                 pdims=(x1 - x0, y1 - y0), depth=z1 - z0,
                 profile="rect", description=description, psets=psets,
                 meta=meta, world_box=box)


def _relocate_head(x, y):
    """F-101 note 3 / detail 2 -- "A HEAD INTERRUPTED BY STRUCTURE IS
    RELOCATED TO THE NEAREST CLEAR TILE, NOT OMITTED".

    The column keep-out square is 1500 mm (750 mm each side of the column
    axis).  A head that falls inside a keep-out square moves, along the axis
    that needs the smaller move, to the nearest 600 mm tile centre that is
    clear of the square.
    """
    half = SPRINKLER_KEEPOUT_HALF + SPRINKLER_SIZE / 2.0
    moved = False
    for (ccx, ccy) in COLUMN_CENTRES:
        if abs(x - ccx) < half and abs(y - ccy) < half:
            sx = -1.0 if x <= ccx else 1.0
            sy = -1.0 if y <= ccy else 1.0
            cx = x
            k = 0
            while abs(cx - ccx) < half:
                k += 1
                cx = x + sx * GRID * k
            cy = y
            k = 0
            while abs(cy - ccy) < half:
                k += 1
                cy = y + sy * GRID * k
            if abs(cx - x) <= abs(cy - y):
                x = cx
            else:
                y = cy
            moved = True
    return x, y, moved


def build_background(m: Model):
    # --- structural slab, access floor, ceiling slab -----------------------
    _box_element(m, "slab", "IfcSlab", "SLAB-01", "StructuralSlab", "FLOOR",
                 (0.0, ROOM_X, 0.0, ROOM_Y, SLAB_BOTTOM, SLAB_TOP),
                 description="Structural slab on grade, TOFS -0.900 (A-301)",
                 psets={"Pset_DCM_Element": {
                     "DCM_Class": "StructuralSlab", "DCM_Category": "Structure",
                     "DCM_SourceSheet": "A-301",
                     "DCM_Note": "TOFS -0.900, 150 thick"},
                     "Pset_DCM_Geometry": {
                         "Width": ROOM_X, "Depth": ROOM_Y, "Thickness": SLAB_THK,
                         "BaseElevation": SLAB_BOTTOM, "TopElevation": SLAB_TOP}})

    _box_element(m, "accessfloor", "IfcCovering", "ACCESS-FLOOR", "AccessFloor",
                 "FLOORING",
                 (0.0, ROOM_X, 0.0, ROOM_Y, PANEL_UNDERSIDE, PANEL_TOP),
                 description="900 mm raised access floor, 600x600 panels, "
                             "35 thick, top of panel = FFL (A-301 / A-602)",
                 psets={"Pset_DCM_Element": {
                     "DCM_Class": "AccessFloor", "DCM_Category": "Floor",
                     "DCM_SourceSheet": "A-101; A-301; A-602",
                     "DCM_Note": "600x600 panels, 35 thick, top = FFL"},
                     "Pset_DCM_Geometry": {
                         "Width": ROOM_X, "Depth": ROOM_Y, "Thickness": PANEL_THK,
                         "BaseElevation": PANEL_UNDERSIDE,
                         "TopElevation": PANEL_TOP, "GridModule": GRID}})

    _box_element(m, "ceiling", "IfcSlab", "CEILING-SLAB-01", "CeilingSlab",
                 "USERDEFINED",
                 (0.0, ROOM_X, 0.0, ROOM_Y, SOFFIT, SOFFIT + CEILING_THK),
                 description="Ceiling slab, soffit +3600 = 3600 clear (A-301)",
                 psets={"Pset_DCM_Element": {
                     "DCM_Class": "CeilingSlab", "DCM_Category": "Structure",
                     "DCM_SourceSheet": "A-301", "DCM_Note": "SOFFIT +3600"},
                     "Pset_DCM_Geometry": {
                         "Width": ROOM_X, "Depth": ROOM_Y,
                         "Thickness": CEILING_THK, "BaseElevation": SOFFIT,
                         "TopElevation": SOFFIT + CEILING_THK}})

    # --- columns -----------------------------------------------------------
    for i, (cx, cy) in enumerate(COLUMN_CENTRES, start=1):
        h = COLUMN_SIZE / 2.0
        _box_element(m, "column-%02d" % i, "IfcColumn", "COLUMN-%02d" % i,
                     "StructuralColumn", "COLUMN",
                     (cx - h, cx + h, cy - h, cy + h, 0.0, CLEAR_HEIGHT),
                     description="600x600 structural column, full clear height "
                                 "(A-101 / A-301)",
                     psets={"Pset_DCM_Element": {
                         "DCM_Class": "StructuralColumn",
                         "DCM_Category": "Structure",
                         "DCM_SourceSheet": "A-101; A-301",
                         "DCM_Note": "runs the full clear height 0..3600"},
                         "Pset_DCM_Geometry": {
                             "Width": COLUMN_SIZE, "Depth": COLUMN_SIZE,
                             "Height": CLEAR_HEIGHT, "BaseElevation": 0.0,
                             "TopElevation": CLEAR_HEIGHT,
                             "GridX": cx, "GridY": cy}},
                     meta={"grid_x": cx, "grid_y": cy})

    # --- RACKS + in-row CRAHs ---------------------------------------------
    rack_no = 0
    crah_in_row = 0
    rows_layout = {}
    for row in ROW_NAMES:
        y0 = ROW_Y0[row]
        y1 = y0 + ROW_DEPTH
        facing = ROW_FACING[row]
        rot = 0.0 if facing == "NORTH" else 180.0
        x = ROW_X0
        seq = 0
        racks_in_row = 0
        crahs_in_row = 0
        for kind, n in ROW_BAYS[row]:
            if kind in ("C", "N"):
                w, d, h = C1 if kind == "C" else N1
                for _ in range(int(n)):
                    racks_in_row += 1
                    seq += 1
                    name = "RACK-%s%02d" % (row, racks_in_row)
                    _box_element(
                        m, "rack-%s" % name, "IfcFurniture", name, "Rack",
                        "USERDEFINED", (x, x + w, y0, y1, 0.0, h), rot_deg=rot,
                        description="%s cabinet %s, 600x600 floor tile, faces %s"
                                    % (kind, name, facing),
                        psets={
                            "Pset_DCM_Element": {
                                "DCM_Class": "Rack", "DCM_Category": "IT",
                                "DCM_Row": row, "DCM_Tag": name,
                                "DCM_Facing": facing,
                                "DCM_FacingAngleDeg": rot,
                                "DCM_Position": seq,
                                "DCM_SourceSheet": "A-101; A-601",
                                "DCM_Type": kind,
                                "DCM_Note": "cabinet front faces %s" % facing},
                            "Pset_DCM_Geometry": {
                                "Width": w, "Depth": d, "Height": h,
                                "BaseElevation": 0.0, "TopElevation": h,
                                "TileColumn": int(x // GRID) + 1,
                                "TileRow": int(y0 // GRID) + 1,
                                "TileSize": GRID, "RotationDeg": rot},
                            "Pset_DCM_Equipment": {
                                "TypeMark": ("C1" if kind == "C" else "N1"), "CabinetWidth": w,
                                "CabinetHeight": h,
                                "RatedPowerKW": RACK_POWER[kind],
                                "FloorLoadKPa": 5.0},
                        },
                        meta={"row": row, "kind": kind, "seq": seq})
                    rack_no += 1
                    x += w
            elif kind == "CU":
                crahs_in_row += 1
                crah_in_row += 1
                seq += 1
                name = "CRAH-%s%02d" % (row, crahs_in_row)
                w, d, h = CU
                _box_element(
                    m, "crah-%s" % name, "IfcUnitaryEquipment", name, "CRAH",
                    "USERDEFINED", (x, x + w, y0, y1, 0.0, h), rot_deg=rot,
                    description="In-row chilled water air handler %s, "
                                "600x1200, faces %s" % (name, facing),
                    psets={
                        "Pset_DCM_Element": {
                            "DCM_Class": "CRAH", "DCM_Category": "Cooling",
                            "DCM_Row": row, "DCM_Tag": name,
                            "DCM_Facing": facing, "DCM_FacingAngleDeg": rot,
                            "DCM_Position": seq,
                            "DCM_SourceSheet": "A-101; A-601",
                            "DCM_Note": "in-row unit, CHW connections from "
                                        "the M-101 header"},
                        "Pset_DCM_Geometry": {
                            "Width": w, "Depth": d, "Height": h,
                            "BaseElevation": 0.0, "TopElevation": h,
                            "TileColumn": int(x // GRID) + 1,
                            "TileRow": int(y0 // GRID) + 1,
                            "TileSize": GRID, "RotationDeg": rot},
                        "Pset_DCM_Equipment": {
                            "TypeMark": "CU", "CabinetWidth": w,
                            "CabinetHeight": h, "AirflowLps": 1000,
                            "Service": "CHW"},
                    },
                    meta={"row": row, "kind": "CU", "seq": seq})
                x += w
            elif kind == "CA":
                x = CROSS_AISLE_X1
            elif kind == "SP":
                x += GRID
            elif kind == "G":
                x += float(n)
        rows_layout[row] = {"x0": ROW_X0, "x1": x, "y0": y0, "y1": y1,
                            "racks": racks_in_row, "crahs": crahs_in_row,
                            "facing": facing}

    # --- perimeter CRAHs ---------------------------------------------------
    pw, pd, ph = PERIM_CRAH
    for i, x in enumerate(PERIM_CRAH_X, start=1):
        name = "CRAH-P%02d" % i
        _box_element(
            m, "crah-%s" % name, "IfcUnitaryEquipment", name, "CRAH",
            "USERDEFINED",
            (x, x + pw, PERIM_CRAH_Y, PERIM_CRAH_Y + pd, 0.0, ph), rot_deg=0.0,
            description="Perimeter chilled water air handler %s, 1200x900, "
                        "faces north (south wall)" % name,
            psets={
                "Pset_DCM_Element": {
                    "DCM_Class": "CRAH", "DCM_Category": "Cooling",
                    "DCM_Row": "PERIMETER", "DCM_Tag": name,
                    "DCM_Facing": "NORTH", "DCM_FacingAngleDeg": 0.0,
                    "DCM_Position": i, "DCM_SourceSheet": "A-101; A-601",
                    "DCM_Note": "perimeter unit; no row header passes it - "
                                "served by the CHW perimeter branch"},
                "Pset_DCM_Geometry": {
                    "Width": pw, "Depth": pd, "Height": ph,
                    "BaseElevation": 0.0, "TopElevation": ph,
                    "TileColumn": int(x // GRID) + 1, "TileRow": 1,
                    "TileSize": GRID, "RotationDeg": 0.0},
                "Pset_DCM_Equipment": {
                    "TypeMark": "CU-P", "CabinetWidth": pw,
                    "CabinetHeight": ph, "AirflowLps": 2000,
                    "Service": "CHW"},
            },
            meta={"row": "PERIMETER", "kind": "CU-P", "seq": i})

    # --- PDUs --------------------------------------------------------------
    dw, dd, dh = PDU
    for i, ((pcx, pcy), (tag, srow, tile, facing, rating)) in enumerate(
            zip(PDU_CENTRES, PDU_SCHEDULE), start=1):
        x, y = pcx - dw / 2.0, pcy - dd / 2.0
        rot = 0.0 if facing == "NORTH" else 180.0
        # 900 mm clear working space in front of the PDU (A-601 "900 FRONT")
        if facing == "NORTH":
            ws = (x, x + dw, y + dd, y + dd + PDU_WORKING_SPACE)
        else:
            ws = (x, x + dw, y - PDU_WORKING_SPACE, y)
        _box_element(
            m, "pdu-%s" % tag, "IfcElectricDistributionBoard", tag, "PDU",
            "USERDEFINED", (x, x + dw, y, y + dd, 0.0, dh), rot_deg=rot,
            description="Power distribution unit %s, 762x813x1959, 225 kVA, "
                        "serves row %s, tile %s, faces %s"
                        % (tag, srow, tile, facing),
            psets={
                "Pset_DCM_Element": {
                    "DCM_Class": "PDU", "DCM_Category": "Power",
                    "DCM_Row": srow, "DCM_Tag": tag,
                    "DCM_Facing": facing, "DCM_FacingAngleDeg": rot,
                    "DCM_Position": i, "DCM_Tile": tile,
                    "DCM_SourceSheet": "A-101; A-601; E-101",
                    "DCM_Note": "1800 mm dedicated electrical space above"},
                "Pset_DCM_Geometry": {
                    "Width": dw, "Depth": dd, "Height": dh,
                    "BaseElevation": 0.0, "TopElevation": dh,
                    "TileColumn": int(x // GRID) + 1,
                    "TileRow": int(y // GRID) + 1,
                    "TileSize": GRID, "RotationDeg": rot},
                "Pset_DCM_Clearance": {
                    "DedicatedSpaceHeight": PDU_DEDICATED_SPACE_H,
                    "DedicatedSpaceBottom": dh,
                    "DedicatedSpaceTop": dh + PDU_DEDICATED_SPACE_H,
                    "WorkingSpaceDepth": PDU_WORKING_SPACE,
                    "WorkingSpaceY0": ws[2], "WorkingSpaceY1": ws[3],
                    "CHWTierBottom": CHW_Z0,
                    "CHWClearanceAboveTop": CHW_Z0 - dh,
                    "ChilledWaterExclusion": "1800 mm above PDU top "
                                             "(1959 .. 3759), no CHW pipe, "
                                             "no tray"},
                "Pset_DCM_Equipment": {
                    "TypeMark": "PDU", "CabinetWidth": dw,
                    "CabinetHeight": dh, "RatedPowerKVA": rating,
                    "ServesRow": srow, "Tile": tile},
            },
            meta={"tag": tag, "x": x, "y": y})

    # --- containment -------------------------------------------------------
    for aisle, geo in CONT_AISLES.items():
        y0, y1 = geo["y0"], geo["y1"]
        ry0 = y0 - CONT_ROOF_OVERHANG
        ry1 = y1 + CONT_ROOF_OVERHANG
        for p, (x0, x1) in enumerate(CONT_ROOF_X, start=1):
            name = "CONT-ROOF-%s-%d" % (aisle, p)
            _box_element(
                m, "roof-%s-%d" % (aisle, p), "IfcBuildingElementProxy", name,
                "ContainmentRoof", "USERDEFINED",
                (x0, x1, ry0, ry1, CONT_ROOF_UNDERSIDE, CONT_ROOF_TOP),
                description="Cold aisle containment roof panel %s, 1400 wide "
                            "(1200 aisle + 100 overhang each side), 55.5 "
                            "thick, underside +2000 (A-602)" % name,
                psets={
                    "Pset_DCM_Element": {
                        "DCM_Class": "ContainmentRoof",
                        "DCM_Category": "Containment",
                        "DCM_Row": aisle, "DCM_Tag": name,
                        "DCM_SourceSheet": "A-602",
                        "DCM_Note": "roof over the cold aisle; sprinkler "
                                    "heads required beneath"},
                    "Pset_DCM_Geometry": {
                        "Width": x1 - x0, "Depth": ry1 - ry0,
                        "RoofWidth": CONT_ROOF_WIDTH,
                        "AisleWidth": y1 - y0,
                        "Thickness": CONT_ROOF_THK,
                        "BaseElevation": CONT_ROOF_UNDERSIDE,
                        "TopElevation": CONT_ROOF_TOP},
                    "Pset_DCM_Fire": {
                        "SprinklerHeadsBeneath": 8,
                        "DeflectorElevation": SPRINKLER_DEFLECTOR_LOW,
                        "Rule": "F-101 heads beneath containment roofs"},
                },
                meta={"aisle": aisle})

        for p, (dx0, dx1) in enumerate(CONT_DOOR_X, start=1):
            name = "CONT-DOOR-%s-%d" % (aisle, p)
            _box_element(
                m, "door-%s-%d" % (aisle, p), "IfcBuildingElementProxy", name,
                "ContainmentDoor", "USERDEFINED",
                (dx0, dx1, y0, y1, 0.0, CONT_DOOR_H),
                description="Cold aisle end door %s, 60 thick x 1200 wide x "
                            "2055.5 high (A-602)" % name,
                psets={
                    "Pset_DCM_Element": {
                        "DCM_Class": "ContainmentDoor",
                        "DCM_Category": "Containment",
                        "DCM_Row": aisle, "DCM_Tag": name,
                        "DCM_SourceSheet": "A-602",
                        "DCM_Note": "4 end doors per cold aisle"},
                    "Pset_DCM_Geometry": {
                        "Width": CONT_DOOR_THK, "Depth": y1 - y0,
                        "Height": CONT_DOOR_H, "BaseElevation": 0.0,
                        "TopElevation": CONT_DOOR_H},
                },
                meta={"aisle": aisle})

    # --- sprinkler heads ---------------------------------------------------
    n_head = 0
    for gy in SPRINKLER_CEIL_Y:
        for gx in SPRINKLER_CEIL_X:
            n_head += 1
            name = "SPR-C%02d" % n_head
            x, y, relocated = _relocate_head(gx, gy)
            _box_element(
                m, "spr-%s" % name, "IfcFireSuppressionTerminal", name,
                "SprinklerHead", "SPRINKLER",
                (x - SPRINKLER_SIZE / 2.0, x + SPRINKLER_SIZE / 2.0,
                 y - SPRINKLER_SIZE / 2.0, y + SPRINKLER_SIZE / 2.0,
                 SPRINKLER_DEFLECTOR, SPRINKLER_DEFLECTOR + 25.0),
                description="Ceiling sprinkler head %s, deflector +3574.6, "
                            "3000 mm grid (F-101)%s"
                            % (name, ", relocated clear of the column "
                                     "keep-out" if relocated else ""),
                psets={
                    "Pset_DCM_Element": {
                        "DCM_Class": "SprinklerHead",
                        "DCM_Category": "Fire", "DCM_Row": "CEILING",
                        "DCM_Tag": name, "DCM_SourceSheet": "F-101",
                        "DCM_Note": "wet pipe, deflector +3574.6 (25.4 below "
                                    "the +3600 soffit)"},
                    "Pset_DCM_Fire": {
                        "DeflectorElevation": SPRINKLER_DEFLECTOR,
                        "MinClearanceBelowDeflector": SPRINKLER_MIN_CLEAR,
                        "ObstructionRule": SPRINKLER_OBSTRUCTION_RULE,
                        "GridModule": SPRINKLER_PITCH,
                        "GridX": x, "GridY": y,
                        "GridXNominal": gx, "GridYNominal": gy,
                        "ColumnKeepOut": SPRINKLER_KEEPOUT,
                        "RelocatedFromGrid": bool(relocated),
                        "ProtectionAreaMax": 20.9,
                        "MaxSpacing": 4600.0},
                },
                meta={"kind": "CEILING", "x": x, "y": y,
                      "deflector": SPRINKLER_DEFLECTOR})

    for aisle, y in SPRINKLER_LOW_Y.items():
        for i, x in enumerate(SPRINKLER_LOW_X, start=1):
            n_head += 1
            name = "SPR-%s%02d" % (aisle, i)
            _box_element(
                m, "spr-%s" % name, "IfcFireSuppressionTerminal", name,
                "SprinklerHead", "SPRINKLER",
                (x - SPRINKLER_SIZE / 2.0, x + SPRINKLER_SIZE / 2.0,
                 y - SPRINKLER_SIZE / 2.0, y + SPRINKLER_SIZE / 2.0,
                 SPRINKLER_DEFLECTOR_LOW, CONT_ROOF_UNDERSIDE),
                description="Sprinkler head %s under the %s cold aisle "
                            "containment roof, deflector +1890 (F-101)"
                            % (name, aisle),
                psets={
                    "Pset_DCM_Element": {
                        "DCM_Class": "SprinklerHead",
                        "DCM_Category": "Fire", "DCM_Row": aisle,
                        "DCM_Tag": name, "DCM_SourceSheet": "F-101",
                        "DCM_Note": "head beneath containment roof, "
                                    "deflector +1890"},
                    "Pset_DCM_Fire": {
                        "DeflectorElevation": SPRINKLER_DEFLECTOR_LOW,
                        "MinClearanceBelowDeflector": SPRINKLER_MIN_CLEAR,
                        "ObstructionRule": SPRINKLER_OBSTRUCTION_RULE,
                        "GridModule": 2400.0, "GridX": x, "GridY": y,
                        "BelowRoofSoffit": (CONT_ROOF_UNDERSIDE
                                            - SPRINKLER_DEFLECTOR_LOW),
                        "RequiredBecause": "containment roof is an "
                                           "obstruction wider than 1200 mm "
                                           "(F-101 note 8)",
                        "ProtectionAreaMax": 20.9,
                        "MaxSpacing": 4600.0},
                },
                meta={"kind": "CONTAINMENT", "x": x, "y": y,
                      "deflector": SPRINKLER_DEFLECTOR_LOW})

    return {"rows": rows_layout, "rack_no": rack_no,
            "crah_in_row": crah_in_row, "sprinklers": n_head}


# ---------------------------------------------------------------------------
# 4.  MEP ROUTES
# ---------------------------------------------------------------------------

def _tray_segments():
    hw = TRAY_W / 2.0
    segs = []
    segs.append(("TRAY-ENTRY", (0.0, TRAY_TRUNK_X - hw + 1.0,
                                SERVICE_ENTRY_Y - hw, SERVICE_ENTRY_Y + hw), "X"))
    segs.append(("TRAY-TRUNK", (TRAY_TRUNK_X - hw, TRAY_TRUNK_X + hw,
                                HEADER_Y[0], HEADER_Y[-1]), "Y"))
    for i, yc in enumerate(HEADER_Y, start=1):
        segs.append(("TRAY-HEADER-%d" % i,
                     (TRAY_TRUNK_X + hw - 1.0, HEADER_X_END, yc - hw, yc + hw),
                     "X"))
    return segs, TRAY_Z0, TRAY_Z1


def _busway_segments():
    hw = BUSWAY_W / 2.0
    segs = []
    segs.append(("BSW-ENTRY", (0.0, BUSWAY_TRUNK_X - hw + 1.0,
                               SERVICE_ENTRY_Y - hw, SERVICE_ENTRY_Y + hw), "X"))
    segs.append(("BSW-TRUNK", (BUSWAY_TRUNK_X - hw, BUSWAY_TRUNK_X + hw,
                               HEADER_Y[0], HEADER_Y[-1]), "Y"))
    for i, yc in enumerate(HEADER_Y, start=1):
        segs.append(("BSW-HEADER-%d" % i,
                     (BUSWAY_TRUNK_X + hw - 1.0, HEADER_X_END, yc - hw, yc + hw),
                     "X"))
    return segs, BUSWAY_Z0, BUSWAY_Z1


def _chw_segments():
    hr = CHW_R
    segs = []
    segs.append(("CHW-ENTRY", (0.0, CHW_TRUNK_X - hr + 1.0,
                               SERVICE_ENTRY_Y - hr, SERVICE_ENTRY_Y + hr), "X"))
    segs.append(("CHW-TRUNK", (CHW_TRUNK_X - hr, CHW_TRUNK_X + hr,
                               CHW_PERIMETER_Y, HEADER_Y[-1]), "Y"))
    for i, yc in enumerate(HEADER_Y, start=1):
        segs.append(("CHW-HEADER-%d" % i,
                     (CHW_TRUNK_X + hr - 1.0, HEADER_X_END, yc - hr, yc + hr),
                     "X"))
    segs.append(("CHW-PERIMETER", (CHW_TRUNK_X + hr - 1.0, CHW_PERIMETER_X_END,
                                   CHW_PERIMETER_Y - hr, CHW_PERIMETER_Y + hr),
                 "Y" if False else "X"))
    return segs, CHW_Z0, CHW_Z1


def _emit_service(m: Model, ifc_class, object_type, predefined_type, service,
                  zone, seg_specs, z0, z1, cross_w, cross_h, profile,
                  source_sheet, serves):
    """Create one element per straight route segment.

    For an X run:  profile XDim = cross_w (world Y), YDim = cross_h (world Z)
    For a Y run:   profile XDim = cross_w (world X), YDim = cross_h (world Z)
    """
    total = 0.0
    out = []
    for name, (x0, x1, y0, y1), axis in seg_specs:
        ex, ey = x1 - x0, y1 - y0
        if axis == "X":
            length = ex
            origin = (x0, (y0 + y1) / 2.0, (z0 + z1) / 2.0)
            # local X -> world Y (cross_w), local Y -> world Z (cross_h)
            pdims = (y1 - y0, z1 - z0)
        else:
            length = ey
            origin = ((x0 + x1) / 2.0, y0, (z0 + z1) / 2.0)
            # local X -> world X (cross_w), local Y -> world -Z (cross_h)
            pdims = (x1 - x0, z1 - z0)
        basis = _axis_basis(axis)
        box = (x0, x1, y0, y1, z0, z1)
        p0 = (x0 if axis == "X" else (x0 + x1) / 2.0,
              (y0 + y1) / 2.0 if axis == "X" else y0,
              (z0 + z1) / 2.0)
        p1 = (x1 if axis == "X" else (x0 + x1) / 2.0,
              (y0 + y1) / 2.0 if axis == "X" else y1,
              (z0 + z1) / 2.0)
        total += length
        out.append((name, box, length, axis))
        m.add("seg-%s" % name, ifc_class, name, object_type, predefined_type,
              origin=origin, basis=basis, pdims=pdims, depth=length,
              profile=profile,
              description="%s %s: %s x %s cross section, centre line "
                          "z %.1f, %.0f mm long (%s axis)"
                          % (service, name, cross_w, cross_h,
                             (z0 + z1) / 2.0, length, axis),
              psets={
                  "Pset_DCM_Element": {
                      "DCM_Class": object_type, "DCM_Category": "MEP",
                      "DCM_Row": ",".join(serves),
                      "DCM_Tag": name,
                      "DCM_SourceSheet": source_sheet,
                      "DCM_Note": "straight axis aligned route segment"},
                  "Pset_DCM_Service": {
                      "Service": service,
                      "SegmentKind": name.split("-", 1)[1],
                      "CrossSectionWidth": cross_w,
                      "CrossSectionHeight": cross_h,
                      "Profile": profile,
                      "Zone": zone,
                      "BottomElevation": z0,
                      "TopElevation": z1,
                      "CentrelineElevation": (z0 + z1) / 2.0,
                      "Axis": axis,
                      "Length": length,
                      "StartX": p0[0], "StartY": p0[1], "StartZ": p0[2],
                      "EndX": p1[0], "EndY": p1[1], "EndZ": p1[2],
                      "HeadroomBelow": z0,
                      "AboveFinishedFloor": bool(z0 >= FFL),
                      "ServesRows": ",".join(serves),
                      "ConnectedToEntry": True,
                  },
                  "Pset_DCM_Clearance": {
                      "MinHeadroom": MIN_HEADROOM,
                      "HeadroomAboveFFL": z0,
                      "SprinklerDeflectorCeiling": SPRINKLER_DEFLECTOR,
                      "ClearBelowCeilingDeflector": SPRINKLER_DEFLECTOR - z1,
                      "MinClearBelowDeflectorRequired": SPRINKLER_MIN_CLEAR,
                      "ObstructionRuleZone": SPRINKLER_OBSTRUCTION_RULE,
                      "TrayBuswaySeparationRequired": TRAY_BUSWAY_SEP,
                      "PipeInsulationThickness": (CHW_JACKET
                                                  if service == "CHW_PIPE" else 0.0),
                      "ClashEnvelopeIncludesInsulation":
                          bool(service == "CHW_PIPE"),
                  },
              },
              meta={"service": service, "zone": zone, "length": length,
                    "axis": axis, "p0": p0, "p1": p1},
              world_box=box)
    return {"segments": out, "length": total, "z0": z0, "z1": z1}


def build_routes(m: Model):
    rec = {}
    tray_segs, tz0, tz1 = _tray_segments()
    rec["TELECOM_CABLE_TRAY"] = _emit_service(
        m, "IfcCableCarrierSegment", "TelecomCableTray", "CABLETRAYSEGMENT",
        "TELECOM_CABLE_TRAY", "OVERHEAD_PLENUM", tray_segs, tz0, tz1,
        TRAY_W, TRAY_H, "rect", "E-101", ROW_NAMES)

    bsw_segs, bz0, bz1 = _busway_segments()
    rec["POWER_BUSWAY"] = _emit_service(
        m, "IfcCableSegment", "PowerBusway", "BUSBARSEGMENT",
        "POWER_BUSWAY", "UNDERFLOOR_PLENUM", bsw_segs, bz0, bz1,
        BUSWAY_W, BUSWAY_H, "rect", "E-101", ROW_NAMES)

    chw_segs, cz0, cz1 = _chw_segments()
    rec["CHW_PIPE"] = _emit_service(
        m, "IfcPipeSegment", "ChilledWaterPipe", "RIGIDSEGMENT",
        "CHW_PIPE", "OVERHEAD_PLENUM", chw_segs, cz0, cz1,
        CHW_INSULATED_OD, CHW_INSULATED_OD, "circle", "M-101",
        ROW_NAMES + ["PERIMETER"])

    rec["supports"] = _emit_supports(m, tray_segs, bsw_segs)
    return rec


# ---------------------------------------------------------------------------
# 4b.  SUPPORTS / HANGERS (diagnostic item 4)
# ---------------------------------------------------------------------------

SUPPORT_MAX_SPACING = 1500.0            # A-602 BW-1 "SUPPORT AT 1500 MAX"
SUPPORT_LEN = 100.0                     # bracket / pedestal length along run
SUPPORT_DEPTH = 50.0                    # tray bracket depth below the tray


def _support_positions(a: float, b: float, max_spacing: float):
    """Centres along a run (a..b) so that no gap exceeds max_spacing."""
    span = b - a
    if span <= 0:
        return []
    n = max(1, int(math.ceil(span / max_spacing)))
    return [a + span * (i + 0.5) / n for i in range(n)]


def _emit_supports(m: Model, tray_segs, bsw_segs):
    """Tray trapeze brackets and busway pedestals.

    ObjectType contains "Support" (diagnostic item 4).  Tray brackets sit
    directly under the tray (top face = tray soffit) and the busway pedestals
    stand on the structural slab up to the busway underside, so neither can
    clash with anything else in the model.  Spacing follows the A-602 note
    "SUPPORT AT 1500 MAX".
    """
    n = 0
    for name, (x0, x1, y0, y1), axis in tray_segs:
        pts = (_support_positions(x0, x1, SUPPORT_MAX_SPACING) if axis == "X"
               else _support_positions(y0, y1, SUPPORT_MAX_SPACING))
        for p in pts:
            n += 1
            if axis == "X":
                box = (p - SUPPORT_LEN / 2.0, p + SUPPORT_LEN / 2.0, y0, y1,
                       TRAY_Z0 - SUPPORT_DEPTH, TRAY_Z0)
            else:
                box = (x0, x1, p - SUPPORT_LEN / 2.0, p + SUPPORT_LEN / 2.0,
                       TRAY_Z0 - SUPPORT_DEPTH, TRAY_Z0)
            _box_element(
                m, "sup-tray-%03d" % n, "IfcBuildingElementProxy",
                "SUP-TRAY-%03d" % n, "TraySupport", "USERDEFINED", box,
                description="Cable tray trapeze support for %s at %.0f mm, "
                            "spacing <= %.0f mm"
                            % (name, p, SUPPORT_MAX_SPACING),
                psets={"Pset_DCM_Element": {
                           "DCM_Class": "Support", "DCM_Category": "Support",
                           "DCM_Tag": "SUP-TRAY-%03d" % n,
                           "DCM_SourceSheet": "A-602",
                           "DCM_Note": "tray support / hanger, %.0f mm max "
                                       "spacing" % SUPPORT_MAX_SPACING,
                           "Supports": name},
                       "Pset_DCM_Geometry": {
                           "Width": box[1] - box[0],
                           "Depth": box[3] - box[2],
                           "Height": box[5] - box[4],
                           "BaseElevation": box[4], "TopElevation": box[5]}},
                meta={"service": "TRAY", "segment": name})

    for name, (x0, x1, y0, y1), axis in bsw_segs:
        pts = (_support_positions(x0, x1, SUPPORT_MAX_SPACING) if axis == "X"
               else _support_positions(y0, y1, SUPPORT_MAX_SPACING))
        for p in pts:
            n += 1
            if axis == "X":
                yc = (y0 + y1) / 2.0
                box = (p - 60.0, p + 60.0, yc - 60.0, yc + 60.0,
                       SLAB_TOP, BUSWAY_Z0)
            else:
                xc = (x0 + x1) / 2.0
                box = (xc - 60.0, xc + 60.0, p - 60.0, p + 60.0,
                       SLAB_TOP, BUSWAY_Z0)
            _box_element(
                m, "sup-bsw-%03d" % n, "IfcBuildingElementProxy",
                "SUP-BSW-%03d" % n, "BuswaySupport", "USERDEFINED", box,
                description="Busway pedestal support for %s at %.0f mm, "
                            "spacing <= %.0f mm (A-602 SUPPORT AT 1500 MAX)"
                            % (name, p, SUPPORT_MAX_SPACING),
                psets={"Pset_DCM_Element": {
                           "DCM_Class": "Support", "DCM_Category": "Support",
                           "DCM_Tag": "SUP-BSW-%03d" % n,
                           "DCM_SourceSheet": "A-602; E-101",
                           "DCM_Note": "busway support, %.0f mm max spacing"
                                       % SUPPORT_MAX_SPACING,
                           "Supports": name},
                       "Pset_DCM_Geometry": {
                           "Width": box[1] - box[0],
                           "Depth": box[3] - box[2],
                           "Height": box[5] - box[4],
                           "BaseElevation": box[4], "TopElevation": box[5]}},
                meta={"service": "BUSWAY", "segment": name})
    return n


# ---------------------------------------------------------------------------
# 5.  BUILD / VALIDATE / WRITE
# ---------------------------------------------------------------------------

def build_model():
    m = Model()
    layout = build_background(m)
    routes = build_routes(m)
    return m, layout, routes


def validate_model(f):
    import ifcopenshell.validate
    logger = _Logger()
    ifcopenshell.validate.validate(f, logger, express_rules=True)
    hard = [s for s in logger.statements if s[0] in ("fatal", "error")]
    return logger.statements, hard


RECONCILIATION_NOTES = [
    {"sheet": "A-101", "note": "room 27.0 x 21.0 m, 128 cabinets "
                                "(119 C1 + 9 N1), 6 rows A-F",
     "applied": "ROOM_X=27000, ROOM_Y=21000; ROW_BAYS literal per row "
                "(22/23/18/23/22/20 = 128 racks)"},
    {"sheet": "A-101 / A-601", "note": "600 x 600 ceiling / floor grid; row "
                                        "bays accumulate from the west end, "
                                        "cross aisle between the two blocks",
     "applied": "west block from x=1800, east block from x=11400 "
                "(CROSS_AISLE_X1); row ends 19200 A / 19800 B / 19400 C / "
                "19800 D / 19200 E / 20200 F, matching the A-101 rack "
                "outlines and the A-601 FIRST/LAST TILE addresses "
                "(D05..AF05, D10..AG10, D14..AF14, D19..AG19, D23..AF23, "
                "D28..AG28)"},
    {"sheet": "A-101", "note": "6 columns 600 x 600 on the 8.4 / 16.8 / "
                                "25.2 m grid at y = 8.4 / 16.8 m, running the "
                                "full clear height",
     "applied": "COLUMN_CENTRES, z 0..3600; every route is kept clear of "
                "the columns"},
    {"sheet": "A-101", "note": "4 perimeter CRAH 1200 x 900 against the "
                                "south wall facing north, 3 in-row CU per row",
     "applied": "PERIM_CRAH_X = 600 / 9000 / 16800 / 25200, y 0..900; 18 "
                "in-row units placed by the bay sequences"},
    {"sheet": "A-301", "note": "FFL 0.000 (top of the 35 mm access-floor "
                                "panel), TOP OF STRUCTURAL SLAB -900, "
                                "SOFFIT +3600, 2600 minimum clear height",
     "applied": "panel 0..-35, slab -900..-1050, soffit 3600, ceiling slab "
                "3600..3750; nothing routed below z = 2600"},
    {"sheet": "A-301 detail 2", "note": "865 PLENUM between the panel "
                                         "underside (-35) and the slab top "
                                         "(-900); 20 CLEAR UNDER PANEL "
                                         "(ANSI/TIA-942-B 8.6.2)",
     "applied": "Pset_DCM_Room UnderFloorPlenumDepth 865, "
                "ClearUnderFloorPanel 20 -> under-floor pathways must stay "
                "below z = -55; the busway top is at -653"},
    {"sheet": "A-301 detail 2", "note": "SPRINKLER DEFLECTOR PLANE 25.4 "
                                         "BELOW SOFFIT",
     "applied": "SPRINKLER_DEFLECTOR = 3600 - 25.4 = 3574.6"},
    {"sheet": "A-601", "note": "C1 600x1200x2000, N1 800x1200x2000, "
                                "CU 600x1200x2000, PDU 762x813x1959, "
                                "8.0 kW per cabinet",
     "applied": "literal sizes; 128 racks, 18 in-row + 4 perimeter CRAHs"},
    {"sheet": "A-601 PDU schedule", "note": "PDU-01..PDU-06, 225 kVA, 1959 "
                                             "high, 900 FRONT working space, "
                                             "front faces S/N/S/N/S/N, tiles "
                                             "AJ05 / AK10 / AJ14 / AK19 / "
                                             "AJ23 / AK28",
     "applied": "tags, facings (rotation 180 / 0), 225 kVA rating and the "
                "900 mm working space in Pset_DCM_Clearance; footprints "
                "placed so the south-west corner stands in the schedule "
                "tile"},
    {"sheet": "A-602 schedule", "note": "containment CAC-BC (rows B/C) and "
                                         "CAC-DE (rows D/E): 2 roof panels "
                                         "per aisle, ROOF WIDTH 1400, "
                                         "thickness 55.5, underside +2000, "
                                         "4 end doors 60 x 2055.5",
     "applied": "roof panels 1400 wide (1200 aisle + 100 overhang each side, "
                "note 3) at y 6500..7900 and 11900..13300, z 2000..2055.5; "
                "8 doors 60 thick x 1200 x 2055.5 at x 1740/10200/11340/"
                "19800"},
    {"sheet": "A-602 pathway schedule", "note": "CT-1 telecom cable tray "
                                                 "683 x 127, BW-1 busway "
                                                 "128 x 147 (SUPPORT AT "
                                                 "1500 MAX), CHW-1 DN100 "
                                                 "OD 114.3 (INSULATE 25 MIN), "
                                                 "all OVERHEAD OR PLENUM, "
                                                 "tray 300 FROM POWER",
     "applied": "TRAY_W/H, BUSWAY_W/H; CHW modelled at the insulated "
                "outside diameter 168.3 with 84.15 radius; busway placed in "
                "the under-floor plenum (also a permitted zone) so the "
                "300 mm tray / busway separation is 3.5 m vertically "
                "(127 + 147 + 300 = 574 > the 515 mm overhead band)"},
    {"sheet": "M-101 note 4", "note": "main size DN100 (NPS 4), bare OD "
                                       "114.3 mm, insulate 25 mm minimum per "
                                       "ASHRAE 90.1 table 6.8.3-2, jacket to "
                                       "the next ASTM C585 size: outside "
                                       "diameter over insulation 168.3 mm, "
                                       "which is what must be coordinated",
     "applied": "CHW_OD 114.3, CHW_JACKET 25.4, CHW_INSULATED_OD 168.3, "
                "CHW_R 84.15 -> the clash envelope is the 168.3 jacket "
                "circle, z 2605..2773.3"},
    {"sheet": "M-101 note 3", "note": "CHW supply and return enter at the "
                                       "west wall and are piped to every CRAH "
                                       "on the sheet - the perimeter gallery "
                                       "and the in-row units alike; a header "
                                       "along every cabinet row",
     "applied": "3 headers on the hot-aisle centre lines y 4500 / 9900 / "
                "15300 plus the CHW-PERIMETER branch at y = 450 serving "
                "CRAH-P01..P04 (worst CRAH distance 1.9 m)"},
    {"sheet": "M-101 note 5", "note": "nothing within the dedicated "
                                       "electrical space above a PDU "
                                       "(NFPA 70 110.26(E))",
     "applied": "CHW (and tray) stop at x = 17500, west of the PDU group "
                "(x >= 21000), so the 1959..3759 dedicated space above every "
                "PDU is free"},
    {"sheet": "E-101", "note": "busway feed and telecom riser enter through "
                                "the west wall at y ~ 10.0 m; PDUs in the "
                                "east aisle",
     "applied": "TRAY-ENTRY, BSW-ENTRY and CHW-ENTRY from x = 0 at "
                "y = 10000"},
    {"sheet": "F-101 notes 1, 4, 5", "note": "63 ceiling heads + 16 in-aisle "
                                              "heads; deflector per section "
                                              "1/A-301; 460 mm clear below "
                                              "every deflector (ANSI/TIA-942)",
     "applied": "63 + 16 = 79 heads; highest service top 2977 leaves 597.6 "
                "mm below the +3574.6 ceiling deflectors and 110 mm below "
                "the +2000 containment roof soffit for the in-aisle heads"},
    {"sheet": "F-101 note 6", "note": "protection area 20.9 m2 per head "
                                       "maximum, 4600 mm maximum spacing "
                                       "(NFPA 13 table 10.2.4.2.1(a))",
     "applied": "3000 mm ceiling grid (9 m2) and 2400 mm in-aisle spacing; "
                "values recorded in Pset_DCM_Fire"},
    {"sheet": "F-101 note 7 / note 8", "note": "no sprinklers below the "
                                                "access floor; the "
                                                "containment roof is an "
                                                "obstruction wider than "
                                                "1200 mm and requires heads "
                                                "beneath it",
     "applied": "no heads in the plenum; 16 heads at deflector +1890 under "
                "the containment roofs"},
    {"sheet": "F-101 note 3 / detail 2", "note": "a head interrupted by "
                                                  "structure is relocated "
                                                  "to the nearest clear tile, "
                                                  "not omitted; column "
                                                  "keep-out 1500",
     "applied": "_relocate_head(): the two grid heads that fell in the "
                "column keep-out squares at (16500, 16500) and (25500, "
                "16500) moved one 600 tile to (15900, 16500) and (26100, "
                "16500); the 3.0 m head count stays 63"},
    {"sheet": "all", "note": "minimum clear height 2600, pathway band "
                              "2600..3115, 460 below every deflector",
     "applied": "CHW z 2605..2773.3, tray z 2850..2977 (both inside the "
                "band); busway z -800..-653 in the 865 plenum"},
]


def write_reconciliation(path, layout, route_lengths, support_count=0):
    data = {
        "project": PROJECT_NAME,
        "source_sheets": ["A-101", "A-301", "A-601", "A-602", "M-101",
                          "E-101", "F-101"],
        "notes": RECONCILIATION_NOTES,
        "route_lengths_mm": route_lengths,
        "total_route_length_mm": round(sum(route_lengths.values())),
        "row_extents_mm": layout["rows"],
        "support_count": support_count,
        "counts": {"racks": layout["rack_no"],
                   "crahs_in_row": layout["crah_in_row"],
                   "crahs_perimeter": len(PERIM_CRAH_X),
                   "pdus": len(PDU_CENTRES),
                   "sprinklers": layout["sprinklers"],
                   "columns": len(COLUMN_CENTRES)},
        "clearances_mm": {
            "tray_top_to_ceiling_deflector": round(SPRINKLER_DEFLECTOR
                                                   - TRAY_Z1, 1),
            "chw_top_to_ceiling_deflector": round(SPRINKLER_DEFLECTOR
                                                  - CHW_Z1, 1),
            "in_aisle_deflector_below_roof_soffit": round(
                CONT_ROOF_UNDERSIDE - SPRINKLER_DEFLECTOR_LOW, 1),
            "tray_busway_vertical_separation": round(TRAY_Z0 - BUSWAY_Z1, 1),
            "chw_below_tray": round(TRAY_Z0 - CHW_Z1, 1),
            "busway_top_below_panel_underside": round(PANEL_UNDERSIDE
                                                      - BUSWAY_Z1, 1),
            "busway_above_slab_top": round(BUSWAY_Z0 - SLAB_TOP, 1),
            "chw_to_pdu_top": round(CHW_Z0 - PDU[2], 1),
            "pdu_dedicated_space_top": round(
                PDU_DEDICATED_SPACE_H + PDU[2], 1),
            "chw_east_end_x": HEADER_X_END,
        },
        "tiers": {
            "chw": [CHW_Z0, round(CHW_Z1, 1)],
            "tray": [TRAY_Z0, TRAY_Z1],
            "busway": [BUSWAY_Z0, BUSWAY_Z1],
            "overhead_zone": [MIN_HEADROOM, PATHWAY_ZONE_TOP],
        },
        "support_max_spacing_mm": SUPPORT_MAX_SPACING,
    }
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2)
    return data


def _stabilise_relationships(f):
    """Give every relationship a content derived GlobalId and a sorted member
    list, so that two runs of this script produce the same file."""
    rels = list(f.by_type("IfcRelationship"))
    keys = {}
    for rel in rels:
        parts = [rel.is_a()]
        for attr in ("RelatedObjects", "RelatedElements"):
            try:
                val = getattr(rel, attr)
            except Exception:                              # pragma: no cover
                val = None
            if isinstance(val, (list, tuple)):
                items = sorted(val, key=lambda e: e.GlobalId)
                setattr(rel, attr, items)
                parts.extend(e.GlobalId for e in items)
        for attr in ("RelatingPropertyDefinition", "RelatingObject",
                     "RelatingStructure", "RelatingType",
                     "RelatingMaterial", "RelatingSystem"):
            try:
                val = getattr(rel, attr)
            except Exception:                              # pragma: no cover
                val = None
            if val is not None and hasattr(val, "GlobalId"):
                parts.append(val.GlobalId)
        keys[rel] = "rel|" + "|".join(parts)

    seen = {}
    for rel in rels:
        k = keys[rel]
        n = seen.get(k, 0) + 1
        seen[k] = n
        if n > 1:
            k = "%s#%d" % (k, n)
        rel.GlobalId = _guid(k)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    out = argv[0] if argv else os.path.join("output", "model.ifc")
    out_dir = os.path.dirname(os.path.abspath(out))
    if out_dir and not os.path.isdir(out_dir):
        os.makedirs(out_dir, exist_ok=True)

    m, layout, routes = build_model()
    f = m.f

    _stabilise_relationships(f)

    statements, hard = validate_model(f)
    for lvl, msg in statements[:20]:
        print("[validate:%s] %s" % (lvl, msg), file=sys.stderr)
    if hard:
        print("SCHEMA VALIDATION FAILED (%d errors)" % len(hard),
              file=sys.stderr)
        return 1
    # a fixed header timestamp keeps the file byte stable between runs
    try:
        f.header.file_name.name = os.path.basename(out)
        f.header.file_name.time_stamp = "2026-01-01T00:00:00+00:00"
    except Exception:                                     # pragma: no cover
        pass
    f.write(out)
    n_sup = routes.get("supports", 0)
    lengths = {k: round(v["length"]) for k, v in routes.items()
               if isinstance(v, dict)}
    print("wrote %s (%d elements)" % (out, len(m.elements)))
    print("route lengths (mm): %s  total %.0f"
          % (lengths, sum(lengths.values())))
    print("supports: %d" % n_sup)
    print("counts: racks=%d crah_in_row=%d crah_perim=%d pdu=%d spr=%d col=%d"
          % (layout["rack_no"], layout["crah_in_row"], len(PERIM_CRAH_X),
             len(PDU_CENTRES), layout["sprinklers"], len(COLUMN_CENTRES)))

    try:
        write_reconciliation(os.path.join(out_dir, "reconciliation.json"),
                             layout, lengths, n_sup)
    except Exception as exc:                              # pragma: no cover
        print("reconciliation.json not written: %s" % exc, file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
