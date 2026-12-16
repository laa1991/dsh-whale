#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
dc_model / hall_seed005_d100  --  coordinated overhead MEP model (IFC4)

Rebuilt from the seven-sheet issue set in input/ (values baked in as literals):

  A-101  equipment plan            room outline (L shaped 27000 x 24000), structural grid
                                   7050/7200/7200 both ways, column 600 sq, access-floor tile
                                   grid 600 mm from the SW internal corner, rack rows, in-row
                                   CRAH bays, PDU line, cold-aisle containment, west service
                                   strip (key note 2), cross aisle with common east edge.
  A-301  building section          slab -600, access floor 35, soffit +3050, clear height 2600,
                                   ceiling deflector 3025 (25.4 below soffit), in-aisle head
                                   deflector 1890 hung from the containment roof soffit.
  A-601  equipment schedules       cabinet / CRAH / PDU sizes, RU, faces, bay sequences.
  A-602  containment / pathway     CT-1 683x127, BW-1 128x147 (support 1500 max), CHW-1 DN100
         / construction data       OD 114.3 + 25 insulate, containment roof 1530 x 55.5 at
                                   underside 2000, 4 panels + 4 end doors 60 x 2055.5,
                                   under-floor pathway zone -600..-55 (545), standoff 460.
  M-101  chilled water             CHW entry at the west wall, 16 CRAH consumers.
  E-101  busway & PDU              telecom/power service entry at the west wall, busway sizes.
  F-101  sprinkler grid            94 ceiling heads on a 2500 grid (7 relocated), 10 in-aisle
                                   heads under the B/C containment roof.

Routing: the whole plenum above finished floor is unusable for services because the 460 mm
sprinkler standoff (3025 - 460 = 2565) falls below the 2600 mm clear height (A-602 detail 4,
"STANDOFF FALLS BELOW THE CLEAR HEIGHT - NO OVERHEAD PATHWAY ZONE IN THIS HALL"), so all
three services are routed in the under-floor pathway zone (-600 .. -55), two tiered groups
(A+B rows at y 4500/4100/4900 and C+D rows at y 9900/9450/10200 - pipe / tray / busway),
three vertical tiers (pipe below busway below tray) so no service can clash with another,
fed from the west service strip and from the service entry at (0, 12500).  Each trunk runs
east to x = 18000, which serves >= 89 % of every row within the 2500 mm corridor without
carrying metal past the point where it is still useful.

Usage:  python3 solution.py [output/model.ifc]
"""

import sys
import os
import json
import math
import hashlib

import numpy as np
import ifcopenshell
import ifcopenshell.guid as ifcguid

# --------------------------------------------------------------------------------------
# 0.  small helpers
# --------------------------------------------------------------------------------------

_GUID_COUNTER = [0]


def det_guid(seed=None):
    """Deterministic IFC GlobalId (the script must be reproducible run to run)."""
    _GUID_COUNTER[0] += 1
    if seed is None:
        seed = "dc_model|hall_seed005_d100|%d" % _GUID_COUNTER[0]
    h = hashlib.md5(str(seed).encode("utf-8")).hexdigest()
    return ifcguid.compress(h)


# --------------------------------------------------------------------------------------
# 1.  drawing facts (all dimensions in millimetres, +X east, +Y north, +Z up, FF = 0)
# --------------------------------------------------------------------------------------

ROOM_OUTLINE = [(0.0, 0.0), (27000.0, 0.0), (27000.0, 15600.0),
                (18600.0, 15600.0), (18600.0, 24000.0), (0.0, 24000.0)]
ROOM_W, ROOM_D = 27000.0, 24000.0

SOFFIT_Z = 3050.0            # A-301 / A-602 ceiling slab soffit
CLEAR_HEIGHT = 2600.0        # A-301 / A-602 minimum clear height
SLAB_TOP_Z = -600.0          # A-602 top of structural slab
FFT = 35.0                   # access floor panel thickness (top of panel = +0)
PANEL_ZONE_TOP = -55.0       # A-602 under-floor pathway zone top (-600 .. -55, 545 mm)
DEFLECTOR_CEIL = 3025.0      # A-602 detail 4 "DEFLECTOR +3025" (A-301: 25.4 below soffit)
DEFLECTOR_AISLE = 1890.0     # A-301 3/A-301 in-aisle heads hang from the roof soffit
SPRINKLER_STANDOFF = 460.0   # A-602 / F-101 note 5
MAX_SPRINKLER_SPACING = 4600.0

TILE = 600.0                 # access-floor tile grid (A-101 note 3)

GRID_X = [7050.0, 14250.0, 21450.0]   # structural grid, dimensions to column centres
GRID_Y = [7050.0, 14250.0, 21450.0]
COL_SIZE = 600.0
COL_H = 3050.0               # columns run FF (+0) to soffit (3050)

# ---- cabinet type schedule (A-601) -----------------------------------------------
CAB_TYPES = {
    "C1": dict(width=600.0, depth=1200.0, ru=42, h=2000.0, kind="Rack", outline="standard"),
    "C2": dict(width=600.0, depth=1070.0, ru=42, h=2000.0, kind="Rack", outline="standard"),
    "N1": dict(width=800.0, depth=1200.0, ru=42, h=2000.0, kind="Rack", outline="heavy"),
    "N2": dict(width=800.0, depth=1070.0, ru=42, h=2000.0, kind="Rack", outline="heavy"),
}

# ---- cabinet schedule rows (A-601) ------------------------------------------------
# first tile / last tile are the tile addresses of the row's west end and of the last
# installed cabinet's south-west corner.  Bay sequences read west -> east.
ROW_SPECS = [
    dict(tag="A", depth=1200.0, facing="SOUTH", tile_first="D05", tile_last="AJ05",
         y0=2400.0, last_rack_end=21600.0,
         seq="4C1 CU 4C1 N1 4C1 CU CA 7C1 SP CU 6C1"),
    dict(tag="B", depth=1070.0, facing="NORTH", tile_first="D10", tile_last="AI10",
         y0=5400.0, last_rack_end=21000.0,
         seq="4C2 CU 3C2 2-600 2C2 2N2 CU CA 2C2 2-600 3C2 CU SP 5C2 2-600"),
    dict(tag="C", depth=1200.0, facing="SOUTH", tile_first="D14", tile_last="AH14",
         y0=7800.0, last_rack_end=20600.0,
         seq="4C1 CU 3C1 2-600 2C1 CU 2C1 CA N1 2-600 4C1 SP CU 4C1 2-600"),
    dict(tag="D", depth=1070.0, facing="NORTH", tile_first="D19", tile_last="AK19",
         y0=10800.0, last_rack_end=22200.0,
         seq="5C2 CU 3C2 2N2 3C2 CU CA 8C2 SP CU 6C2"),
]
SPARE_BAY = 600.0            # A-101 / A-601: the SP (spare) bay is one 600 tile
ROW_X0 = 1800.0              # tile column D (A-101 note 3: SW corner stands in tile D..)
CROSS_AISLE_EAST = 12600.0   # A-101 note 5: the aisle's east edge is common to every row
ROW_WEST_END = {"A": 21600.0, "B": 22200.0, "C": 21800.0, "D": 22200.0}

# ---- CRAH schedule (A-601) --------------------------------------------------------
CRAH_PERIMETER = [           # tag, x0, y0, w, d, h
    dict(tag="CRAH-01", tile="B01", x0=600.0, y0=0.0),
    dict(tag="CRAH-02", tile="P01", x0=9000.0, y0=0.0),
    dict(tag="CRAH-03", tile="AC01", x0=16800.0, y0=0.0),
    dict(tag="CRAH-04", tile="AQ01", x0=25200.0, y0=0.0),
]
CRAH_PERIM_W, CRAH_PERIM_D, CRAH_PERIM_H = 1200.0, 900.0, 2000.0

# ---- PDU schedule (A-601) ---------------------------------------------------------
PDU_SPECS = [
    dict(tag="PDU-01", row="A", tile="AN05", x0=23400.0, y0=2400.0, facing="SOUTH", kva=225),
    dict(tag="PDU-02", row="B", tile="AM10", x0=22800.0, y0=6470.0 - 813.0, facing="NORTH", kva=225),
    dict(tag="PDU-03", row="C", tile="AL14", x0=22200.0, y0=7800.0, facing="SOUTH", kva=225),
    dict(tag="PDU-04", row="D", tile="AO19", x0=24000.0, y0=11870.0 - 813.0, facing="NORTH", kva=225),
]
PDU_W, PDU_D, PDU_H = 762.0, 813.0, 1959.0
PDU_DEDICATED_SPACE = 1800.0     # no chilled water in the 1800 mm space above a PDU

# ---- cold-aisle containment (A-602) ----------------------------------------------
CONT_ROOF_WIDTH = 1530.0     # aisle width (1330) plus 100 overhang onto the cabinet tops
CONT_ROOF_THK = 55.5
CONT_ROOF_UNDERSIDE = 2000.0
CONT_DOOR_THK = 60.0
CONT_DOOR_H = 2055.5
CONT_AISLE_Y0, CONT_AISLE_Y1 = 6470.0, 7800.0     # row B front to row C front (1330 clear)
CONT_ROOF_Y0 = CONT_AISLE_Y0 - (CONT_ROOF_WIDTH - (CONT_AISLE_Y1 - CONT_AISLE_Y0)) / 2.0
CONT_ROOF_Y1 = CONT_ROOF_Y0 + CONT_ROOF_WIDTH

# ---- pathway sections (A-602) -----------------------------------------------------
TRAY_W, TRAY_H = 683.0, 127.0                 # CT-1 cable tray / ladder
BUS_W, BUS_H = 128.0, 147.0                   # BW-1 busway
CHW_OD = 114.3                                # CHW-1 steel pipe DN100
CHW_INS = 25.0                                # 25 min insulation
CHW_W = CHW_OD + 2.0 * CHW_INS                # 164.3 overall
TRAY_BUS_SEP = 300.0                          # 300 from power
BUS_SUPPORT_MAX = 1500.0                      # support at 1500 max

# vertical tiers inside the under-floor pathway zone (-600 .. -55), stacked so that the
# three services never share a z band and may therefore cross freely in plan.
#   tray  (CT-1, 127)  -182.0 .. -55.0     top tier, hung off the access floor pedestals
#   busway(BW-1, 147)  -349.0 .. -202.0    20 mm below the tray, on 251 mm support posts
#   CHW   (CHW-1, 164.3) -516.3 .. -352.0  bottom tier, 3 mm clear of the busway soffit
TRAY_TOP = PANEL_ZONE_TOP                     # -55
TRAY_Z0 = TRAY_TOP - TRAY_H                   # -182
BUS_TOP = TRAY_Z0 - 20.0                      # -202
BUS_Z0 = BUS_TOP - BUS_H                      # -349
CHW_TOP = BUS_Z0 - 3.0                        # -352
CHW_Z0 = CHW_TOP - CHW_W                      # -516.3

# service entry (E-101 / M-101): west wall, 12500 from the south wall
ENTRY = (0.0, 12500.0)

# ---- service routing --------------------------------------------------------------
# two east-west groups, each with the pipe / tray / busway tiers stacked south -> north
GRP_AB = dict(pipe_y=4500.0, tray_y=4100.0, bus_y=4900.0)
GRP_CD = dict(pipe_y=9900.0, tray_y=9400.0, bus_y=10200.0)
ENTRY_Y_TRAY_PIPE = 12150.0                   # tray entry stub
ENTRY_Y_CHW = 12500.0                         # CHW entry stub (on the entry point)
ENTRY_Y_BUS = 12930.0                         # busway entry stub, 300+ from the tray
SPINE_X_TRAY_PIPE = 900.0                     # west service strip (A-101 key note 2), tray
SPINE_X_PIPE = 400.0                          # west service strip, CHW
SPINE_X_BUS = 1700.0                          # west service strip, busway
TRUNK_X_END = 18000.0                         # east end of the row trunks
CHW_TRUNK_X_END = 25882.15                    # CHW continues east to CRAH-04 branch
BUS_LINK_X = 18600.0

# ---- sprinkler heads (F-101) ------------------------------------------------------
SPR_GRID_STEP = 2500.0
SPR_GRID_OFF = 1250.0
SPR_RELOCATED = {
    (16250.0, 16250.0): (17338.0, 16250.0),
    (16250.0, 18750.0): (17338.0, 18750.0),
    (16250.0, 21250.0): (17338.0, 21250.0),
    (16250.0, 23750.0): (17338.0, 23750.0),
    (18750.0, 13750.0): (18750.0, 14360.0),
    (23750.0, 13750.0): (23750.0, 14360.0),
    (26250.0, 13750.0): (26250.0, 14360.0),
}
SPR_INAISLE_Y = CONT_AISLE_Y0 + (CONT_AISLE_Y1 - CONT_AISLE_Y0) / 2.0     # 7135, head line
SPR_INAISLE_X = [2272.0, 4240.0, 6212.0, 7809.0, 10852.0,
                 13227.0, 14997.0, 16807.0, 18624.0, 20435.0]
SPR_HEAD_SIZE = 60.0
SPR_HEAD_THK = 25.4


# --------------------------------------------------------------------------------------
# 2.  layout generation from the drawing facts
# --------------------------------------------------------------------------------------

def in_room(x, y):
    """True when the point lies inside the L-shaped room outline."""
    if not (0.0 <= x <= ROOM_W and 0.0 <= y <= ROOM_D):
        return False
    if x > 18600.0 and y > 15600.0:
        return False
    return True


def build_layout():
    """Racks, in-row CRAHs, perimeter CRAHs, PDUs, columns, containment, heads.

    Bay sequences are laid out west -> east from the SW corner of tile D (x = 1800, the
    first tile address of every row on A-601):  nC1/nC2 = n cabinets of that type,
    CU = in-row CRAH bay, N1/N2 = 800-wide distributor rack, SP = one spare 600 tile,
    2-600 = 2-tile bay open to structure (1200), CA = cross aisle (the aisle east edge,
    12600, is common to every row - A-101 note 5, so the aisle re-registers the row).
    """
    racks, crahs_inrow = [], []
    for spec in ROW_SPECS:
        tag = spec["tag"]
        depth = spec["depth"]
        y0 = spec["y0"]
        y1 = y0 + depth
        x = ROW_X0
        n_rack = 0
        n_crah = 0
        for tok in spec["seq"].split():
            if tok == "CA":
                x = CROSS_AISLE_EAST
                continue
            i = 0
            while i < len(tok) and tok[i].isdigit():
                i += 1
            cnt = int(tok[:i]) if i else 1
            rest = tok[i:]
            if rest == "SP":
                x += SPARE_BAY                # spare position: left empty, not in contract
                continue
            if rest.startswith("-"):          # "2-600": n x 600 bay open to structure
                x += cnt * float(rest[1:])
                continue
            if rest == "CU":
                for _ in range(cnt):
                    n_crah += 1
                    crahs_inrow.append(dict(
                        tag="CRAH-%s%02d" % (tag, n_crah), row=tag,
                        x0=x, y0=y0, x1=x + TILE, y1=y1,
                        w=TILE, d=depth, h=2000.0, facing=spec["facing"],
                        service="CHILLED WATER DN50", capacity_kw=50.0, airflow=9000.0))
                    x += TILE
                continue
            if rest in CAB_TYPES:
                ct = CAB_TYPES[rest]
                for _ in range(cnt):
                    n_rack += 1
                    racks.append(dict(
                        tag="RACK-%s%02d" % (tag, n_rack), row=tag, type=rest,
                        x0=x, y0=y0, x1=x + ct["width"], y1=y1,
                        w=ct["width"], d=depth, h=ct["h"], ru=ct["ru"],
                        facing=spec["facing"]))
                    x += ct["width"]
                continue
            raise ValueError("unknown bay token %r in row %s" % (tok, tag))
        spec["x_end"] = x
        spec["n_rack"] = n_rack
        spec["n_crah"] = n_crah
        spec["last_rack_end"] = max(r["x1"] for r in racks if r["row"] == tag)

    columns = []
    for gx in GRID_X:
        for gy in GRID_Y:
            if not in_room(gx, gy):
                continue
            columns.append(dict(tag="COL-%d-%d" % (int(gx), int(gy)),
                                x0=gx - COL_SIZE / 2, y0=gy - COL_SIZE / 2,
                                x1=gx + COL_SIZE / 2, y1=gy + COL_SIZE / 2,
                                h=COL_H))

    crah_perim = []
    for c in CRAH_PERIMETER:
        crah_perim.append(dict(tag=c["tag"], tile=c["tile"], row="PERIMETER",
                               x0=c["x0"], y0=c["y0"],
                               x1=c["x0"] + CRAH_PERIM_W, y1=c["y0"] + CRAH_PERIM_D,
                               w=CRAH_PERIM_W, d=CRAH_PERIM_D, h=CRAH_PERIM_H,
                               facing="NORTH", service="CHILLED WATER DN100",
                               capacity_kw=100.0, airflow=20000.0))

    pdus = []
    for p in PDU_SPECS:
        pdus.append(dict(tag=p["tag"], tile=p["tile"], row=p["row"], facing=p["facing"],
                         x0=p["x0"], y0=p["y0"], x1=p["x0"] + PDU_W, y1=p["y0"] + PDU_D,
                         w=PDU_W, d=PDU_D, h=PDU_H, kva=p["kva"],
                         working_space=900.0))

    # cold-aisle containment CAC-BC (rows B/C): two runs broken by the cross aisle; each
    # run is two roof panels (split on the structural column that stands in the aisle)
    # with an end door at each end -> 4 panels + 4 doors as scheduled on A-602.
    cont_segments = [
        dict(tag="CAC-BC-1", x0=ROW_X0, x1=10800.0, panels=[(1860.0, 6750.0), (7350.0, 10740.0)]),
        dict(tag="CAC-BC-2", x0=CROSS_AISLE_EAST, x1=21150.0,
             panels=[(12660.0, 13950.0), (14550.0, 21090.0)]),
    ]

    heads = []
    k = 0
    for j in range(10):
        for i in range(11):
            x = SPR_GRID_OFF + SPR_GRID_STEP * i
            y = SPR_GRID_OFF + SPR_GRID_STEP * j
            if not in_room(x, y):
                continue
            if (x, y) in SPR_RELOCATED:
                x, y = SPR_RELOCATED[(x, y)]
                note = "relocated clear of structure (F-101 detail 2)"
            else:
                note = "grid"
            k += 1
            heads.append(dict(tag="SPR-C%03d" % k, kind="CEILING", x=x, y=y,
                              z=DEFLECTOR_CEIL, note=note))
    for i, x in enumerate(SPR_INAISLE_X):
        heads.append(dict(tag="SPR-A%03d" % (i + 1), kind="IN-AISLE", x=x, y=SPR_INAISLE_Y,
                          z=DEFLECTOR_AISLE, note="under CAC-BC roof, hangs from roof soffit"))

    return dict(racks=racks, crahs_inrow=crahs_inrow, crah_perim=crah_perim, pdus=pdus,
                columns=columns, cont_segments=cont_segments, heads=heads)


# --------------------------------------------------------------------------------------
# 3.  service routing: axis aligned boxes (x0, x1, y0, y1, z0, z1) in mm
# --------------------------------------------------------------------------------------

def _seg(service, tag, axis, x0, x1, y0, y1, z0, z1, start, end, tier, note=""):
    return dict(service=service, tag=tag, axis=axis, x0=x0, x1=x1, y0=y0, y1=y1,
                z0=z0, z1=z1, start=start, end=end, tier=tier, note=note)


def build_routes():
    segs = []

    # ---------------- CT-1 telecom cable tray (683 x 127), top tier -----------------
    tw = TRAY_W / 2.0
    z0, z1 = TRAY_Z0, TRAY_TOP
    segs.append(_seg("TRAY", "CT-1-01", "X", 0.0, SPINE_X_TRAY_PIPE + tw,
                     ENTRY_Y_TRAY_PIPE - tw, ENTRY_Y_TRAY_PIPE + tw, z0, z1,
                     (0.0, ENTRY_Y_TRAY_PIPE), (SPINE_X_TRAY_PIPE, ENTRY_Y_TRAY_PIPE),
                     "entry stub", "from the service entry marked on E-101"))
    segs.append(_seg("TRAY", "CT-1-02", "Y", SPINE_X_TRAY_PIPE - tw, SPINE_X_TRAY_PIPE + tw,
                     GRP_AB["tray_y"] + tw, ENTRY_Y_TRAY_PIPE - tw, z0, z1,
                     (SPINE_X_TRAY_PIPE, GRP_AB["tray_y"]), (SPINE_X_TRAY_PIPE, ENTRY_Y_TRAY_PIPE),
                     "west spine", "A-101 key note 2 west service strip"))
    segs.append(_seg("TRAY", "CT-1-03", "X", SPINE_X_TRAY_PIPE - tw, TRUNK_X_END,
                     GRP_AB["tray_y"] - tw, GRP_AB["tray_y"] + tw, z0, z1,
                     (SPINE_X_TRAY_PIPE, GRP_AB["tray_y"]), (TRUNK_X_END, GRP_AB["tray_y"]),
                     "row trunk A/B", "serves rows A and B"))
    segs.append(_seg("TRAY", "CT-1-04", "X", SPINE_X_TRAY_PIPE + tw, TRUNK_X_END,
                     GRP_CD["tray_y"] - tw, GRP_CD["tray_y"] + tw, z0, z1,
                     (SPINE_X_TRAY_PIPE, GRP_CD["tray_y"]), (TRUNK_X_END, GRP_CD["tray_y"]),
                     "row trunk C/D", "serves rows C and D"))

    # ---------------- BW-1 power busway (128 x 147), middle tier --------------------
    bw = BUS_W / 2.0
    z0, z1 = BUS_Z0, BUS_TOP
    segs.append(_seg("BUSWAY", "BW-1-01", "X", 0.0, SPINE_X_BUS + bw,
                     ENTRY_Y_BUS - bw, ENTRY_Y_BUS + bw, z0, z1,
                     (0.0, ENTRY_Y_BUS), (SPINE_X_BUS, ENTRY_Y_BUS),
                     "entry stub", "from the service entry marked on E-101"))
    segs.append(_seg("BUSWAY", "BW-1-02", "Y", SPINE_X_BUS - bw, SPINE_X_BUS + bw,
                     GRP_CD["bus_y"] - bw, ENTRY_Y_BUS - bw, z0, z1,
                     (SPINE_X_BUS, GRP_CD["bus_y"]), (SPINE_X_BUS, ENTRY_Y_BUS),
                     "west spine", "A-101 key note 2 west service strip"))
    segs.append(_seg("BUSWAY", "BW-1-03", "X", SPINE_X_BUS + bw, BUS_LINK_X + bw,
                     GRP_CD["bus_y"] - bw, GRP_CD["bus_y"] + bw, z0, z1,
                     (SPINE_X_BUS, GRP_CD["bus_y"]), (BUS_LINK_X, GRP_CD["bus_y"]),
                     "row trunk C/D", "serves rows C and D"))
    segs.append(_seg("BUSWAY", "BW-1-04", "Y", BUS_LINK_X - bw, BUS_LINK_X + bw,
                     GRP_AB["bus_y"] + bw, GRP_CD["bus_y"] - bw, z0, z1,
                     (BUS_LINK_X, GRP_CD["bus_y"]), (BUS_LINK_X, GRP_AB["bus_y"]),
                     "east link", "links the C/D trunk to the A/B trunk at the east end"))
    segs.append(_seg("BUSWAY", "BW-1-05", "X", SPINE_X_BUS + bw, BUS_LINK_X - bw,
                     GRP_AB["bus_y"] - bw, GRP_AB["bus_y"] + bw, z0, z1,
                     (BUS_LINK_X, GRP_AB["bus_y"]), (SPINE_X_BUS, GRP_AB["bus_y"]),
                     "row trunk A/B", "serves rows A and B"))

    # ---------------- CHW-1 chilled water DN100 + 25 insulation, bottom tier -------
    cw = CHW_W / 2.0
    z0, z1 = CHW_Z0, CHW_TOP
    segs.append(_seg("CHW", "CHW-1-01", "X", 0.0, SPINE_X_PIPE + cw,
                     ENTRY_Y_CHW - cw, ENTRY_Y_CHW + cw, z0, z1,
                     (0.0, ENTRY_Y_CHW), (SPINE_X_PIPE, ENTRY_Y_CHW),
                     "entry stub", "from the service entry marked on M-101"))
    segs.append(_seg("CHW", "CHW-1-02", "Y", SPINE_X_PIPE - cw, SPINE_X_PIPE + cw,
                     GRP_AB["pipe_y"] + cw, ENTRY_Y_CHW - cw, z0, z1,
                     (SPINE_X_PIPE, GRP_AB["pipe_y"]), (SPINE_X_PIPE, ENTRY_Y_CHW),
                     "west spine", "A-101 key note 2 west service strip"))
    segs.append(_seg("CHW", "CHW-1-03", "X", SPINE_X_PIPE - cw, CHW_TRUNK_X_END,
                     GRP_AB["pipe_y"] - cw, GRP_AB["pipe_y"] + cw, z0, z1,
                     (SPINE_X_PIPE, GRP_AB["pipe_y"]), (CHW_TRUNK_X_END, GRP_AB["pipe_y"]),
                     "row trunk A/B", "serves the row A/B CRAHs and runs east to CRAH-04"))
    segs.append(_seg("CHW", "CHW-1-04", "X", SPINE_X_PIPE + cw, TRUNK_X_END,
                     GRP_CD["pipe_y"] - cw, GRP_CD["pipe_y"] + cw, z0, z1,
                     (SPINE_X_PIPE, GRP_CD["pipe_y"]), (TRUNK_X_END, GRP_CD["pipe_y"]),
                     "row trunk C/D", "serves the row C/D CRAHs"))
    # perimeter CRAH branches (A/B trunk -> north face of CRAH-01..04 at y = 900)
    for i, c in enumerate(CRAH_PERIMETER):
        xc = c["x0"] + CRAH_PERIM_W / 2.0
        segs.append(_seg("CHW", "CHW-1-1%d" % (i + 1), "Y", xc - cw, xc + cw,
                         CRAH_PERIM_D, GRP_AB["pipe_y"] - cw, z0, z1,
                         (xc, GRP_AB["pipe_y"]), (xc, CRAH_PERIM_D),
                         "perimeter CRAH branch", "reaches %s" % c["tag"]))

    # ---------------- supports: BW-1 support at 1500 max ---------------------------
    supports = []
    for s in segs:
        if s["service"] != "BUSWAY":
            continue
        if s["axis"] == "X":
            length = s["x1"] - s["x0"]
            xa, yb = s["x0"], (s["y0"] + s["y1"]) / 2.0
            n = max(1, int(math.ceil(length / 1400.0)))
            pts = [(xa + (i + 0.5) * length / n) for i in range(n)]
            for p in pts:
                supports.append(dict(tag="SUP-%s-%.0f" % (s["tag"], p), x0=p - 50.0, x1=p + 50.0,
                                     y0=yb - bw, y1=yb + bw, z0=BUS_TOP, z1=-FFT,
                                     host=s["tag"]))
        else:
            length = s["y1"] - s["y0"]
            ya = s["y0"]
            xb = (s["x0"] + s["x1"]) / 2.0
            n = max(1, int(math.ceil(length / 1400.0)))
            pts = [(ya + (i + 0.5) * length / n) for i in range(n)]
            for p in pts:
                supports.append(dict(tag="SUP-%s-%.0f" % (s["tag"], p), x0=xb - bw, x1=xb + bw,
                                     y0=p - 50.0, y1=p + 50.0, z0=BUS_TOP, z1=-FFT,
                                     host=s["tag"]))
    return segs, supports


# --------------------------------------------------------------------------------------
# 4.  drops / terminations (diagnostic, modelled as proxies)
# --------------------------------------------------------------------------------------

def build_drops(layout):
    drops = []
    cw = CHW_W / 2.0
    # CHW terminations at the four perimeter CRAHs (riser at the end of each branch)
    for c in CRAH_PERIMETER:
        xc = c["x0"] + CRAH_PERIM_W / 2.0
        drops.append(dict(kind="Termination", service="CHW", tag="DROP-CHW-%s" % c["tag"],
                          obj="CHW Termination",
                          x0=xc - 50.0, x1=xc + 50.0, y0=CRAH_PERIM_D - 50.0,
                          y1=CRAH_PERIM_D + 50.0, z0=CHW_TOP, z1=PANEL_ZONE_TOP,
                          note="riser at the end of the perimeter CRAH branch", serves=c["tag"]))
    # CHW terminations at the in-row CRAHs: horizontal tap from the aisle trunk to the
    # unit face plus a short vertical riser into the unit
    for c in layout["crahs_inrow"]:
        xc = (c["x0"] + c["x1"]) / 2.0
        row = c["row"]
        grp = GRP_AB if row in ("A", "B") else GRP_CD
        if grp["pipe_y"] > c["y1"]:
            ya, yb, yface = c["y1"], grp["pipe_y"] - cw, c["y1"]
        else:
            ya, yb, yface = grp["pipe_y"] + cw, c["y0"], c["y0"]
        drops.append(dict(kind="Tap", service="CHW", tag="DROP-CHW-%s" % c["tag"],
                          obj="CHW Tap", x0=xc - cw, x1=xc + cw, y0=ya, y1=yb,
                          z0=CHW_Z0, z1=CHW_TOP,
                          note="horizontal tap from the aisle trunk to the in-row CRAH",
                          serves=c["tag"]))
        drops.append(dict(kind="Termination", service="CHW",
                          tag="DROP-CHW-R-%s" % c["tag"], obj="CHW Termination",
                          x0=xc - 50.0, x1=xc + 50.0, y0=yface - 50.0, y1=yface + 50.0,
                          z0=CHW_TOP, z1=PANEL_ZONE_TOP,
                          note="vertical riser into the in-row CRAH", serves=c["tag"]))
    # tray / busway row drops (one per row, at the first cabinet of the row)
    for spec in ROW_SPECS:
        tag = spec["tag"]
        grp = GRP_AB if tag in ("A", "B") else GRP_CD
        x = ROW_X0 + 300.0
        if tag in ("A", "C"):
            ty0, ty1 = grp["tray_y"] - TRAY_W / 2.0 - 150.0, grp["tray_y"] - TRAY_W / 2.0
        else:
            ty0, ty1 = grp["tray_y"] + TRAY_W / 2.0, grp["tray_y"] + TRAY_W / 2.0 + 150.0
        drops.append(dict(kind="Drop", service="TRAY", tag="DROP-TRAY-R%s" % tag,
                          obj="Tray Drop", x0=x - 50.0, x1=x + 50.0, y0=ty0, y1=ty1,
                          z0=TRAY_Z0, z1=TRAY_TOP,
                          note="row drop off the tray trunk (row %s)" % tag, serves="ROW-" + tag))
        if tag in ("A", "C"):
            by0, by1 = grp["bus_y"] - BUS_W / 2.0 - 150.0, grp["bus_y"] - BUS_W / 2.0
        else:
            by0, by1 = grp["bus_y"] + BUS_W / 2.0, grp["bus_y"] + BUS_W / 2.0 + 150.0
        drops.append(dict(kind="Tap", service="BUSWAY", tag="DROP-BUS-R%s" % tag,
                          obj="Busway Tap", x0=x - 50.0, x1=x + 50.0, y0=by0, y1=by1,
                          z0=BUS_Z0, z1=BUS_TOP,
                          note="row tap off the busway trunk (row %s)" % tag, serves="ROW-" + tag))
    return drops


# --------------------------------------------------------------------------------------
# 5.  clearance / compliance computations (diagnostics)
# --------------------------------------------------------------------------------------

def box_gap_x(a, b):
    return max(a["x0"] - b["x1"], b["x0"] - a["x1"], 0.0)


def box_gap_y(a, b):
    return max(a["y0"] - b["y1"], b["y0"] - a["y1"], 0.0)


def box_gap_z(a, b):
    return max(a["z0"] - b["z1"], b["z0"] - a["z1"], 0.0)


def box_overlap(a, b):
    return (min(a["x1"], b["x1"]) - max(a["x0"], b["x0"]),
            min(a["y1"], b["y1"]) - max(a["y0"], b["y0"]),
            min(a["z1"], b["z1"]) - max(a["z0"], b["z0"]))


def pair_separation(a, b):
    """Clear separation of two boxes on the axis with the largest gap."""
    return max(box_gap_x(a, b), box_gap_y(a, b))


def boxes_clash(a, b, tol=2.0):
    ox, oy, oz = box_overlap(a, b)
    return ox > tol and oy > tol and oz > tol


def compute_diagnostics(layout, segs, drops, supports):
    diag = {}

    # --- sprinkler heads: vertical clearance from the top of each service under it ---
    highest_svc_top = max(s["z1"] for s in segs)
    head_rows = []
    for h in layout["heads"]:
        top = h["z"]
        best = None
        under = []
        for s in segs:
            if s["x0"] <= h["x"] <= s["x1"] and s["y0"] <= h["y"] <= s["y1"]:
                c = top - s["z1"]
                under.append((s["tag"], round(c, 1)))
                if best is None or c < best:
                    best = c
        # distance in plan to the nearest service run (any service)
        near = None
        for s in segs:
            dx = max(s["x0"] - h["x"], 0.0, h["x"] - s["x1"])
            dy = max(s["y0"] - h["y"], 0.0, h["y"] - s["y1"])
            d = math.hypot(dx, dy)
            if near is None or d < near[1]:
                near = (s["tag"], d, s["service"], round(top - s["z1"], 1))
        head_rows.append(dict(tag=h["tag"], kind=h["kind"], x=h["x"], y=h["y"], z=top,
                              clearance_mm=None if best is None else round(best, 1),
                              clearance_to_highest_service_mm=round(top - highest_svc_top, 1),
                              services_over=under,
                              nearest_service=near))

    def head_clear(kind=None):
        vals = [r["clearance_mm"] for r in head_rows
                if r["clearance_mm"] is not None and (kind is None or r["kind"] == kind)]
        if not vals:
            # nothing runs directly under this head type: report the clearance from the
            # top of the highest service run in the hall to the deflector
            vals = [r["clearance_to_highest_service_mm"] for r in head_rows
                    if kind is None or r["kind"] == kind]
        return None if not vals else min(vals)

    diag["heads"] = head_rows
    diag["min_head_clearance_ceiling"] = head_clear("CEILING")
    diag["min_head_clearance_in_aisle"] = head_clear("IN-AISLE")

    # --- tray / busway separation for every pair -----------------------------------
    tray = [s for s in segs if s["service"] == "TRAY"]
    bus = [s for s in segs if s["service"] == "BUSWAY"]
    pairs = []
    for t in tray:
        m = None
        for b in bus:
            zsep = box_gap_z(t, b)
            xsep = box_gap_x(t, b)
            ysep = box_gap_y(t, b)
            sep = max(xsep, ysep, zsep)
            if m is None or sep < m:
                m = sep
        pairs.append((t["tag"], round(m, 1)))
    diag["tray_bus_min_sep"] = min(v for _, v in pairs)
    diag["tray_bus_pairs"] = pairs

    # --- PDU dedicated space vs CHW ------------------------------------------------
    pdu_rows = []
    for p in layout["pdus"]:
        pbox = dict(x0=p["x0"], x1=p["x1"], y0=p["y0"], y1=p["y1"], z0=0.0, z1=p["h"])
        dz = None
        in_ded = False
        for s in segs:
            if s["service"] != "CHW":
                continue
            ox, oy, oz = box_overlap(pbox, s)
            delta = s["z1"] - p["h"]
            if ox > 0 and oy > 0:
                # horizontal footprint overlaps: vertical delta to the pipe
                if dz is None or abs(delta) < abs(dz):
                    dz = delta
                if s["z1"] > p["h"] and s["z0"] < p["h"] + PDU_DEDICATED_SPACE:
                    in_ded = True
        if dz is None:
            # no CHW footprint overlap: use the nearest run in plan
            for s in segs:
                if s["service"] != "CHW":
                    continue
                dx = max(s["x0"] - p["x1"], 0.0, p["x0"] - s["x1"])
                dy = max(s["y0"] - p["y1"], 0.0, p["y0"] - s["y1"])
                d = math.hypot(dx, dy)
                if dz is None or d < dz[1]:
                    dz = (s["tag"], d, round(s["z1"] - p["h"], 1))
            dz = dz[2] if dz else None
        pdu_rows.append(dict(tag=p["tag"], top_mm=p["h"],
                             nearest_chw_delta_z_mm=None if dz is None else round(dz, 1),
                             chw_in_dedicated_space=in_ded))
    diag["pdus"] = pdu_rows

    # --- under-floor / overhead split ----------------------------------------------
    split = {}
    for svc in ("TRAY", "BUSWAY", "CHW"):
        under = over = 0.0
        for s in segs:
            if s["service"] != svc:
                continue
            L = max(s["x1"] - s["x0"], s["y1"] - s["y0"])
            if s["z1"] <= 0.0:
                under += L
            elif s["z0"] >= 0.0:
                over += L
        split[svc] = dict(underfloor_mm=round(under, 1), overhead_mm=round(over, 1),
                          total_mm=round(under + over, 1))
    diag["split"] = split

    # --- elevation bands ------------------------------------------------------------
    bands = {}
    for svc in ("TRAY", "BUSWAY", "CHW"):
        inband = above = below = 0.0
        for s in segs:
            if s["service"] != svc:
                continue
            L = max(s["x1"] - s["x0"], s["y1"] - s["y0"])
            if s["z0"] >= SLAB_TOP_Z - 0.01 and s["z1"] <= PANEL_ZONE_TOP + 0.01:
                inband += L          # inside the under-floor pathway zone
            elif s["z0"] >= 0.0:
                above += L
            elif s["z1"] < 0.0:
                below += L
        bands[svc] = dict(underfloor_zone_mm=round(inband, 1),
                          above_ff_mm=round(above, 1), below_zone_mm=round(below, 1))
    diag["bands"] = bands

    # --- supports --------------------------------------------------------------------
    sup_max = 0.0
    for s in segs:
        if s["service"] != "BUSWAY":
            continue
        L = max(s["x1"] - s["x0"], s["y1"] - s["y0"])
        own = [u for u in supports if u["host"] == s["tag"]]
        if not own:
            sup_max = max(sup_max, L)
            continue
        if s["axis"] == "X":
            cs = sorted([(u["x0"] + u["x1"]) / 2.0 for u in own])
            gaps = [cs[0] - s["x0"]] + [cs[i + 1] - cs[i] for i in range(len(cs) - 1)] + \
                   [s["x1"] - cs[-1]]
        else:
            cs = sorted([(u["y0"] + u["y1"]) / 2.0 for u in own])
            gaps = [cs[0] - s["y0"]] + [cs[i + 1] - cs[i] for i in range(len(cs) - 1)] + \
                   [s["y1"] - cs[-1]]
        sup_max = max(sup_max, max(gaps))
    diag["busway_max_unsupported_span_mm"] = round(sup_max, 1)
    diag["n_supports"] = len(supports)
    diag["n_drops"] = len(drops)
    return diag


# --------------------------------------------------------------------------------------
# 6.  self check (clashes / coverage) -- run before writing, reported on stderr
# --------------------------------------------------------------------------------------

def self_check(layout, segs, drops, supports):
    solids = []
    for r in layout["racks"]:
        solids.append(("rack", r["tag"], dict(r, z0=0.0, z1=r["h"])))
    for c in layout["crahs_inrow"] + layout["crah_perim"]:
        solids.append(("crah", c["tag"], dict(c, z0=0.0, z1=c["h"])))
    for p in layout["pdus"]:
        solids.append(("pdu", p["tag"], dict(p, z0=0.0, z1=p["h"])))
    for c in layout["columns"]:
        solids.append(("column", c["tag"], dict(c, z0=0.0, z1=c["h"])))
    for h in layout["heads"]:
        solids.append(("head", h["tag"],
                       dict(x0=h["x"] - SPR_HEAD_SIZE / 2, x1=h["x"] + SPR_HEAD_SIZE / 2,
                            y0=h["y"] - SPR_HEAD_SIZE / 2, y1=h["y"] + SPR_HEAD_SIZE / 2,
                            z0=h["z"], z1=h["z"] + SPR_HEAD_THK)))
    for sg in layout["cont_segments"]:
        for k, (a, b) in enumerate(sg["panels"]):
            solids.append(("cont_roof", "%s-P%d" % (sg["tag"], k + 1),
                           dict(x0=a, x1=b, y0=CONT_ROOF_Y0, y1=CONT_ROOF_Y1,
                                z0=CONT_ROOF_UNDERSIDE, z1=CONT_ROOF_UNDERSIDE + CONT_ROOF_THK)))
        for d, xx in enumerate((sg["x0"], sg["x1"] - CONT_DOOR_THK)):
            solids.append(("cont_door", "%s-D%d" % (sg["tag"], d),
                           dict(x0=xx, x1=xx + CONT_DOOR_THK, y0=CONT_AISLE_Y0, y1=CONT_AISLE_Y1,
                                z0=0.0, z1=CONT_DOOR_H)))
    # access floor
    solids.append(("floor", "ACCESS-FLOOR",
                   dict(x0=0.0, x1=ROOM_W, y0=0.0, y1=ROOM_D, z0=-FFT, z1=0.0)))

    services = [dict(s, tag=s["tag"]) for s in segs]
    for d in drops:
        services.append(d)
    for u in supports:
        services.append(u)

    clashes = []
    for i, a in enumerate(services):
        for b in solids:
            if boxes_clash(a, b[2], 2.0):
                clashes.append((a["tag"], b[1], box_overlap(a, b[2])))
    for i in range(len(services)):
        for j in range(i + 1, len(services)):
            if boxes_clash(services[i], services[j], 2.0):
                clashes.append((services[i]["tag"], services[j]["tag"],
                                box_overlap(services[i], services[j])))

    # coverage of every row by every service (>= 80 % of the row length within 2500 mm)
    cov = {}
    for spec in ROW_SPECS:
        tag = spec["tag"]
        ymid = spec["y0"] + spec["depth"] / 2.0
        x0, x1 = ROW_X0, spec["x_end"]
        rowlen = x1 - x0
        for svc in ("TRAY", "BUSWAY", "CHW"):
            # sample the row length, check distance from the service run in plan
            hit = 0
            n = 400
            for k in range(n):
                xs = x0 + (k + 0.5) * rowlen / n
                ok = False
                for s in segs:
                    if s["service"] != svc:
                        continue
                    dx = max(s["x0"] - xs, xs - s["x1"], 0.0)
                    dy = max(s["y0"] - ymid, ymid - s["y1"], 0.0)
                    if math.hypot(dx, dy) <= 2500.0:
                        ok = True
                        break
                if ok:
                    hit += 1
            cov[(tag, svc)] = 100.0 * hit / n
    return clashes, cov


# --------------------------------------------------------------------------------------
# 7.  IFC4 writer
# --------------------------------------------------------------------------------------

FACING_ROT = {"NORTH": 0.0, "SOUTH": 180.0, "EAST": -90.0, "WEST": 90.0}


class IfcWriter(object):
    def __init__(self):
        self.f = ifcopenshell.file(schema="IFC4")
        f = self.f
        self.g = lambda: det_guid()

        # ---- units: millimetre project units -----------------------------------
        length = f.create_entity("IfcSIUnit", UnitType="LENGTHUNIT", Prefix="MILLI", Name="METRE")
        area = f.create_entity("IfcSIUnit", UnitType="AREAUNIT", Prefix=None, Name="SQUARE_METRE")
        vol = f.create_entity("IfcSIUnit", UnitType="VOLUMEUNIT", Prefix=None, Name="CUBIC_METRE")
        ang = f.create_entity("IfcSIUnit", UnitType="PLANEANGLEUNIT", Prefix=None, Name="RADIAN")
        self.units = f.create_entity("IfcUnitAssignment", Units=[length, area, vol, ang])

        origin3 = f.create_entity("IfcAxis2Placement3D",
                                  Location=f.create_entity("IfcCartesianPoint", (0.0, 0.0, 0.0)),
                                  Axis=f.create_entity("IfcDirection", (0.0, 0.0, 1.0)),
                                  RefDirection=f.create_entity("IfcDirection", (1.0, 0.0, 0.0)))
        self.ctx = f.create_entity("IfcGeometricRepresentationContext",
                                   ContextIdentifier="Model", ContextType="Model",
                                   CoordinateSpaceDimension=3, Precision=1.0e-5,
                                   WorldCoordinateSystem=origin3, TrueNorth=None)
        self.body_ctx = f.create_entity(
            "IfcGeometricRepresentationSubContext", ContextIdentifier="Body",
            ContextType="Model", ParentContext=self.ctx, TargetView="MODEL_VIEW",
            UserDefinedTargetView=None)
        self.project = f.create_entity(
            "IfcProject", GlobalId=self.g(), OwnerHistory=None,
            Name="dc_model hall_seed005_d100", Description="Coordinated MEP model - data hall",
            ObjectType="DataHall", LongName="Data hall seed005 d100", Phase="Design",
            RepresentationContexts=[self.ctx], UnitsInContext=self.units)
        self.site = f.create_entity(
            "IfcSite", GlobalId=self.g(), OwnerHistory=None, Name="Site",
            Description=None, ObjectType=None, ObjectPlacement=self._placement(None, 0, 0, 0, 0.0),
            Representation=None, LongName=None, CompositionType="ELEMENT",
            RefLatitude=None, RefLongitude=None, RefElevation=None,
            LandTitleNumber=None, SiteAddress=None)
        self.building = f.create_entity(
            "IfcBuilding", GlobalId=self.g(), OwnerHistory=None, Name="Data Hall 1",
            Description="Meridian Data Center Phase 1 - Data Hall 1", ObjectType="Building",
            ObjectPlacement=self._placement(None, 0, 0, 0, 0.0), Representation=None,
            LongName=None, CompositionType="ELEMENT", ElevationOfRefHeight=0.0,
            ElevationOfTerrain=0.0, BuildingAddress=None)
        self.storey_pl = self._placement(None, 0, 0, 0, 0.0)
        self.storey = f.create_entity(
            "IfcBuildingStorey", GlobalId=self.g(), OwnerHistory=None, Name="Data Hall 1",
            Description="Finished floor level 0 = top of access floor panel",
            ObjectType="Storey", ObjectPlacement=self.storey_pl, Representation=None,
            LongName="LEVEL_0", CompositionType="ELEMENT", Elevation=0.0)
        f.create_entity("IfcRelAggregates", GlobalId=self.g(), OwnerHistory=None, Name=None,
                        Description=None, RelatingObject=self.project,
                        RelatedObjects=[self.site])
        f.create_entity("IfcRelAggregates", GlobalId=self.g(), OwnerHistory=None, Name=None,
                        Description=None, RelatingObject=self.site, RelatedObjects=[self.building])
        f.create_entity("IfcRelAggregates", GlobalId=self.g(), OwnerHistory=None, Name=None,
                        Description=None, RelatingObject=self.building,
                        RelatedObjects=[self.storey])
        self.products = []

    # -- placement: translations in METRES, rotation about the footprint centre ------
    def _placement(self, rel_to, x_mm, y_mm, z_mm, rot_deg):
        f = self.f
        a = math.radians(rot_deg)
        loc = f.create_entity("IfcCartesianPoint", (x_mm / 1000.0, y_mm / 1000.0, z_mm / 1000.0))
        ax = f.create_entity("IfcDirection", (0.0, 0.0, 1.0))
        rd = f.create_entity("IfcDirection", (round(math.cos(a), 12), round(math.sin(a), 12), 0.0))
        a2p = f.create_entity("IfcAxis2Placement3D", Location=loc, Axis=ax, RefDirection=rd)
        return f.create_entity("IfcLocalPlacement", PlacementRelTo=rel_to,
                               RelativePlacement=a2p)

    def _val(self, v):
        f = self.f
        if isinstance(v, bool):
            return f.create_entity("IfcBoolean", v)
        if isinstance(v, int):
            return f.create_entity("IfcInteger", v)
        if isinstance(v, float):
            return f.create_entity("IfcReal", v)
        return f.create_entity("IfcLabel", str(v))

    def add_pset(self, obj, name, props):
        f = self.f
        props = [(k, v) for k, v in props.items() if v is not None]
        if not props:
            return
        pset = f.create_entity(
            "IfcPropertySet", GlobalId=self.g(), OwnerHistory=None, Name=name, Description=None,
            HasProperties=[f.create_entity("IfcPropertySingleValue", Name=k, Description=None,
                                           NominalValue=self._val(v), Unit=None)
                           for k, v in props])
        f.create_entity("IfcRelDefinesByProperties", GlobalId=self.g(), OwnerHistory=None,
                        Name=None, Description=None, RelatedObjects=[obj],
                        RelatingPropertyDefinition=pset)

    def add_solid(self, ifc_class, name, tag, object_type, predefined, poly, z_base, height,
                  cx, cy, rot_deg=0.0, description=None, predefined_attr="PredefinedType"):
        """Add one extruded-polygon product; `poly` are 2D points in mm about (cx, cy)."""
        f = self.f
        pts = list(poly) + [poly[0]]
        outer = f.create_entity(
            "IfcPolyline", Points=[f.create_entity("IfcCartesianPoint", (float(p[0]), float(p[1])))
                                   for p in pts])
        prof = f.create_entity("IfcArbitraryClosedProfileDef", ProfileType="AREA",
                               ProfileName=name, OuterCurve=outer)
        o2p = f.create_entity(
            "IfcAxis2Placement3D",
            Location=f.create_entity("IfcCartesianPoint", (0.0, 0.0, 0.0)),
            Axis=f.create_entity("IfcDirection", (0.0, 0.0, 1.0)),
            RefDirection=f.create_entity("IfcDirection", (1.0, 0.0, 0.0)))
        solid = f.create_entity("IfcExtrudedAreaSolid", SweptArea=prof, Position=o2p,
                                ExtrudedDirection=f.create_entity("IfcDirection", (0.0, 0.0, 1.0)),
                                Depth=float(height))
        rep = f.create_entity("IfcShapeRepresentation", ContextOfItems=self.body_ctx,
                              RepresentationIdentifier="Body", RepresentationType="SweptSolid",
                              Items=[solid])
        shape = f.create_entity("IfcProductDefinitionShape", Name=None, Description=None,
                                Representations=[rep])
        pl = self._placement(self.storey_pl, cx, cy, z_base, rot_deg)
        kw = dict(GlobalId=self.g(), OwnerHistory=None, Name=name, Description=description,
                  ObjectType=object_type, ObjectPlacement=pl, Representation=shape, Tag=tag)
        if predefined is not None:
            kw[predefined_attr] = predefined
        obj = f.create_entity(ifc_class, **kw)
        self.products.append(obj)
        # generic placement / elevation record on every element
        xs = [q[0] for q in poly]
        ys = [q[1] for q in poly]
        pw, pd = max(xs) - min(xs), max(ys) - min(ys)
        a = math.radians(rot_deg)
        ex = abs(math.cos(a)) * pw / 2.0 + abs(math.sin(a)) * pd / 2.0
        ey = abs(math.sin(a)) * pw / 2.0 + abs(math.cos(a)) * pd / 2.0
        self.add_pset(obj, "Pset_DCM_Placement", dict(
            CentreX_mm=round(cx, 1), CentreY_mm=round(cy, 1),
            BaseElevation_mm=round(z_base, 1), TopElevation_mm=round(z_base + height, 1),
            Height_mm=round(height, 1), ProfileWidth_mm=round(pw, 1),
            ProfileDepth_mm=round(pd, 1), Rotation_deg=round(rot_deg, 1),
            RotationAxis="Z", RotationCentre="footprint centre",
            PlacementTranslation_m="%.3f,%.3f,%.3f" % (cx / 1000.0, cy / 1000.0,
                                                       z_base / 1000.0),
            FootprintX0_mm=round(cx - ex, 1), FootprintX1_mm=round(cx + ex, 1),
            FootprintY0_mm=round(cy - ey, 1), FootprintY1_mm=round(cy + ey, 1)))
        return obj

    def finish(self, path):
        f = self.f
        f.create_entity("IfcRelContainedInSpatialStructure", GlobalId=self.g(),
                        OwnerHistory=None, Name="Data Hall 1 contents", Description=None,
                        RelatedElements=self.products, RelatingStructure=self.storey)
        try:                                    # deterministic header (fixed time stamp)
            f.header.file_name.time_stamp = "2025-01-01T00:00:00"
        except Exception:
            pass
        f.write(path)


def rect(w, h):
    """Rectangle of width w (local X) and depth h (local Y) about the footprint centre."""
    return [(-w / 2.0, -h / 2.0), (w / 2.0, -h / 2.0), (w / 2.0, h / 2.0), (-w / 2.0, h / 2.0)]


def footprint_centre(b):
    return ((b["x0"] + b["x1"]) / 2.0, (b["y0"] + b["y1"]) / 2.0)


def build_ifc(layout, segs, supports, drops, diag, out_path):
    w = IfcWriter()
    f = w.f

    FACE_NOTE = "local +Y is the cabinet front face; placement sits at the footprint centre"

    # ---------------- access floor ------------------------------------------------
    floor = w.add_solid("IfcSlab", "Access floor 600 tile grid, 35 thk", "ACCESS-FLOOR",
                        "Access Floor", "FLOOR", ROOM_OUTLINE, -FFT, FFT, 0.0, 0.0,
                        description="Access floor panel, 600 x 600 tile grid from the SW "
                                    "internal corner (A-101 note 3 / A-602)")
    w.add_pset(floor, "Pset_DCM_Common", dict(Tag="ACCESS-FLOOR", ElementClass="IfcSlab",
                                              ObjectType="Access Floor", DrawingRef="A-101/A-602"))
    w.add_pset(floor, "Pset_DCM_AccessFloor", dict(
        TileSize_mm=600.0, PanelThickness_mm=FFT, TopElevation_mm=0.0,
        BottomElevation_mm=-FFT, GridOrigin_mm="SW internal corner (0,0)",
        TopOfStructuralSlab_mm=SLAB_TOP_Z, UnderFloorPathwayZoneTop_mm=PANEL_ZONE_TOP))

    # ---------------- columns ------------------------------------------------------
    for c in layout["columns"]:
        cx, cy = footprint_centre(c)
        obj = w.add_solid("IfcColumn", "Structural column", c["tag"], "Structural Column",
                          "COLUMN", rect(COL_SIZE, COL_SIZE), 0.0, COL_H, cx, cy,
                          description="600 x 600 column, FF +0 to soffit +3050")
        w.add_pset(obj, "Pset_DCM_Common", dict(Tag=c["tag"], ElementClass="IfcColumn",
                                                ObjectType="Structural Column", DrawingRef="A-101"))
        w.add_pset(obj, "Pset_DCM_Column", dict(Width_mm=COL_SIZE, Depth_mm=COL_SIZE,
                                                Height_mm=COL_H, TopElevation_mm=SOFFIT_Z,
                                                GridX_mm=cx, GridY_mm=cy,
                                                StructuralGrid_mm="7050/7200/7200",
                                                RunsFullClearHeight=True))

    # ---------------- racks ---------------------------------------------------------
    for r in layout["racks"]:
        cx, cy = footprint_centre(r)
        rot = FACING_ROT[r["facing"]]
        obj = w.add_solid("IfcFurniture", "Rack %s" % r["tag"], r["tag"], "Rack", "USERDEFINED",
                          rect(r["w"], r["d"]), 0.0, r["h"], cx, cy, rot,
                          description="%s, %d RU, front faces %s" % (r["type"], r["ru"], r["facing"]))
        w.add_pset(obj, "Pset_DCM_Common", dict(
            Tag=r["tag"], ElementClass="IfcFurniture", ObjectType="Rack",
            PredefinedType="USERDEFINED", DrawingRef="A-101/A-601"))
        w.add_pset(obj, "Pset_DCM_Rack", dict(
            CabinetType=r["type"], Row=r["row"], Width_mm=r["w"], Depth_mm=r["d"],
            Height_mm=r["h"], RU=r["ru"], Facing=r["facing"], Rotation_deg=rot,
            FrontFaceDirection=r["facing"], FacingConvention=FACE_NOTE,
            FootprintCentreX_mm=cx, FootprintCentreY_mm=cy, BaseElevation_mm=0.0,
            TileGrid_mm=600.0, Power_kW=8.0, Load_kg=1363.0))

    # ---------------- CRAHs ---------------------------------------------------------
    for c in layout["crahs_inrow"] + layout["crah_perim"]:
        cx, cy = footprint_centre(c)
        rot = FACING_ROT[c["facing"]]
        obj = w.add_solid("IfcFlowTerminal", "CRAH %s" % c["tag"], c["tag"], "CRAH", None,
                          rect(c["w"], c["d"]), 0.0, c["h"], cx, cy, rot,
                          description="Computer room air handler, front faces %s" % c["facing"])
        w.add_pset(obj, "Pset_DCM_Common", dict(
            Tag=c["tag"], ElementClass="IfcFlowTerminal", ObjectType="CRAH",
            DrawingRef="A-101/A-601/M-101",
            TileAddress=c.get("tile")))
        w.add_pset(obj, "Pset_DCM_CRAH", dict(
            Row=c["row"], Width_mm=c["w"], Depth_mm=c["d"], Height_mm=c["h"],
            Facing=c["facing"], Rotation_deg=rot, FacingConvention=FACE_NOTE,
            FootprintCentreX_mm=cx, FootprintCentreY_mm=cy,
            Capacity_kW=c["capacity_kw"], Airflow_m3h=c["airflow"], Service=c["service"],
            ChilledWaterConsumer=True))

    # ---------------- PDUs ----------------------------------------------------------
    for p in layout["pdus"]:
        cx, cy = footprint_centre(p)
        rot = FACING_ROT[p["facing"]]
        obj = w.add_solid("IfcElectricDistributionBoard", "PDU %s" % p["tag"], p["tag"], "PDU",
                          "USERDEFINED", rect(p["w"], p["d"]), 0.0, p["h"], cx, cy, rot,
                          description="Power distribution unit, front flush with its row front")
        w.add_pset(obj, "Pset_DCM_Common", dict(
            Tag=p["tag"], ElementClass="IfcElectricDistributionBoard", ObjectType="PDU",
            PredefinedType="USERDEFINED", DrawingRef="A-101/A-601/E-101",
            TileAddress=p["tile"]))
        drow = [r for r in diag["pdus"] if r["tag"] == p["tag"]][0]
        w.add_pset(obj, "Pset_DCM_PDU", dict(
            ServesRow=p["row"], Width_mm=p["w"], Depth_mm=p["d"], Height_mm=p["h"],
            Facing=p["facing"], Rotation_deg=rot, FacingConvention=FACE_NOTE,
            FootprintCentreX_mm=cx, FootprintCentreY_mm=cy,
            Rating_kVA=p["kva"], WorkingSpace_mm=p["working_space"],
            DedicatedSpaceAbove_mm=PDU_DEDICATED_SPACE,
            TopElevation_mm=p["h"],
            ChilledWaterInDedicatedSpace=drow["chw_in_dedicated_space"],
            NearestCHWDeltaZ_mm=drow["nearest_chw_delta_z_mm"],
            NearestCHWClearance_mm=drow["nearest_chw_delta_z_mm"],
            DedicatedSpaceClearOfCHW=not drow["chw_in_dedicated_space"]))

    # ---------------- containment ----------------------------------------------------
    for sg in layout["cont_segments"]:
        cy = (CONT_ROOF_Y0 + CONT_ROOF_Y1) / 2.0
        for k, (a, b) in enumerate(sg["panels"]):
            cx = (a + b) / 2.0
            obj = w.add_solid("IfcBuildingElementProxy", "Containment roof panel",
                              "%s-P%d" % (sg["tag"], k + 1), "Containment Roof Panel", None,
                              rect(b - a, CONT_ROOF_Y1 - CONT_ROOF_Y0),
                              CONT_ROOF_UNDERSIDE, CONT_ROOF_THK, cx, cy, 0.0,
                              description="Cold-aisle containment roof panel over the B/C aisle")
            w.add_pset(obj, "Pset_DCM_Common", dict(
                Tag="%s-P%d" % (sg["tag"], k + 1), ElementClass="IfcBuildingElementProxy",
                ObjectType="Containment Roof Panel", DrawingRef="A-101/A-602"))
            w.add_pset(obj, "Pset_DCM_Containment", dict(
                Segment=sg["tag"], Kind="Roof Panel", Width_mm=CONT_ROOF_WIDTH,
                Thickness_mm=CONT_ROOF_THK, Underside_mm=CONT_ROOF_UNDERSIDE,
                TopElevation_mm=CONT_ROOF_UNDERSIDE + CONT_ROOF_THK,
                Contains="ROWS B / C", FixedObstruction=True))
        for d, xx in enumerate((sg["x0"], sg["x1"] - CONT_DOOR_THK)):
            cx = xx + CONT_DOOR_THK / 2.0
            cy = (CONT_AISLE_Y0 + CONT_AISLE_Y1) / 2.0
            obj = w.add_solid("IfcBuildingElementProxy", "Containment end door",
                              "%s-D%d" % (sg["tag"], d + 1), "Containment End Door", None,
                              rect(CONT_DOOR_THK, CONT_AISLE_Y1 - CONT_AISLE_Y0), 0.0, CONT_DOOR_H,
                              cx, cy, 0.0, description="Cold-aisle containment end door")
            w.add_pset(obj, "Pset_DCM_Common", dict(
                Tag="%s-D%d" % (sg["tag"], d + 1), ElementClass="IfcBuildingElementProxy",
                ObjectType="Containment End Door", DrawingRef="A-101/A-602"))
            w.add_pset(obj, "Pset_DCM_Containment", dict(
                Segment=sg["tag"], Kind="End Door", Thickness_mm=CONT_DOOR_THK,
                Height_mm=CONT_DOOR_H, Width_mm=CONT_AISLE_Y1 - CONT_AISLE_Y0))

    # ---------------- sprinkler heads -------------------------------------------------
    head_diag = {r["tag"]: r for r in diag["heads"]}
    for h in layout["heads"]:
        obj = w.add_solid("IfcFireSuppressionTerminal", "Sprinkler head", h["tag"],
                          "Sprinkler Head", "SPRINKLER", rect(SPR_HEAD_SIZE, SPR_HEAD_SIZE),
                          h["z"], SPR_HEAD_THK, h["x"], h["y"], 0.0,
                          description="%s sprinkler head, deflector at %+.1f" % (h["kind"], h["z"]))
        dr = head_diag[h["tag"]]
        w.add_pset(obj, "Pset_DCM_Common", dict(
            Tag=h["tag"], ElementClass="IfcFireSuppressionTerminal", ObjectType="Sprinkler Head",
            PredefinedType="SPRINKLER", DrawingRef="F-101/A-301"))
        near = dr["nearest_service"]
        w.add_pset(obj, "Pset_DCM_SprinklerHead", dict(
            HeadType=h["kind"], DeflectorElevation_mm=h["z"], Standoff_mm=SPRINKLER_STANDOFF,
            MinServiceClearance_mm=dr["clearance_mm"],
            ClearanceToHighestService_mm=dr["clearance_to_highest_service_mm"],
            ServicesUnder=",".join(t for t, _ in dr["services_over"]) or "none",
            ServiceClearancesUnder_mm=",".join("%s:%.1f" % (t, c)
                                               for t, c in dr["services_over"]) or "none",
            NearestService=("%s (%s) %.1f mm below deflector" %
                            (near[0], near[2], near[3])) if near else "none",
            GridNote=h["note"],
            HeadSize_mm=SPR_HEAD_SIZE,
            ClearZone_mm="%.0f mm below the deflector left clear (F-101 note 5)"
                         % SPRINKLER_STANDOFF))

    # ---------------- services --------------------------------------------------------
    svc_class = {
        "TRAY": ("IfcCableCarrierSegment", "CABLETRAYSEGMENT", "Telecom Cable Tray", "CT-1", TRAY_W, TRAY_H),
        "BUSWAY": ("IfcCableSegment", "BUSBARSEGMENT", "Power Busway", "BW-1", BUS_W, BUS_H),
        "CHW": ("IfcPipeSegment", "RIGIDSEGMENT", "Chilled Water Pipe", "CHW-1", CHW_W, CHW_W),
    }
    tb_pairs = dict(diag["tray_bus_pairs"])
    for s in segs:
        cls, predef, otype, sect, sw, sh = svc_class[s["service"]]
        cx = (s["x0"] + s["x1"]) / 2.0
        cy = (s["y0"] + s["y1"]) / 2.0
        if s["axis"] == "X":
            wd, dp = s["x1"] - s["x0"], s["y1"] - s["y0"]
        else:
            wd, dp = s["x1"] - s["x0"], s["y1"] - s["y0"]
        L = max(s["x1"] - s["x0"], s["y1"] - s["y0"])
        obj = w.add_solid(cls, "%s %s" % (otype, s["tag"]), s["tag"], otype, predef,
                          rect(wd, dp), s["z0"], s["z1"] - s["z0"], cx, cy, 0.0,
                          description="%s segment %s (%s)" % (otype, s["tag"], s["note"]))
        along_x = s["axis"] == "X"
        props = dict(
            Service=otype, SectionTag=sect, SegmentTag=s["tag"], SectionWidth_mm=sw,
            SectionHeight_mm=sh, Length_mm=round(L, 1), Axis=s["axis"],
            Tier=s["tier"], RouteNote=s["note"],
            StartX_mm=round(s["start"][0], 1), StartY_mm=round(s["start"][1], 1),
            EndX_mm=round(s["end"][0], 1), EndY_mm=round(s["end"][1], 1),
            BottomElevation_mm=round(s["z0"], 1), TopElevation_mm=round(s["z1"], 1),
            CentrelineElevation_mm=round((s["z0"] + s["z1"]) / 2.0, 1),
            PermittedZone="OVERHEAD OR PLENUM", Zone="UNDER-FLOOR PLENUM",
            InUnderFloorPathwayZone=True, BelowFinishedFloor=True,
            CrossSectionAlongX_mm=round(s["x1"] - s["x0"], 1),
            CrossSectionAlongY_mm=round(s["y1"] - s["y0"], 1))
        if s["service"] == "CHW":
            props.update(PipeOD_mm=CHW_OD, InsulationThickness_mm=CHW_INS,
                         InsulatedOD_mm=round(CHW_W, 1), Service="Chilled Water")
        if s["service"] == "BUSWAY":
            props.update(SupportSpacingMax_mm=BUS_SUPPORT_MAX,
                         SupportSpacingProvided_mm=round(diag["busway_max_unsupported_span_mm"], 1))
        if s["service"] == "TRAY":
            props.update(SeparationFromPowerRequired_mm=TRAY_BUS_SEP,
                         MinSeparationToBusway_mm=tb_pairs.get(s["tag"]))
            props.update(Service="Telecom Cable Tray")
        if s["service"] == "BUSWAY":
            props.update(Service="Power Busway")
        w.add_pset(obj, "Pset_DCM_Common", dict(
            Tag=s["tag"], ElementClass=cls, ObjectType=otype, PredefinedType=predef,
            DrawingRef="A-602/M-101/E-101"))
        w.add_pset(obj, "Pset_DCM_ServiceSegment", props)
        w.add_pset(obj, "Pset_DCM_Route", dict(
            RouteTag="MEP-%s" % sect, SegmentIndex=s["tag"], Tier=s["tier"],
            Axis=s["axis"], Length_mm=round(L, 1),
            Elevation_mm=round((s["z0"] + s["z1"]) / 2.0, 1),
            TopElevation_mm=round(s["z1"], 1), BottomElevation_mm=round(s["z0"], 1)))

    # ---------------- supports --------------------------------------------------------
    for u in supports:
        cx, cy = (u["x0"] + u["x1"]) / 2.0, (u["y0"] + u["y1"]) / 2.0
        obj = w.add_solid("IfcBuildingElementProxy", "Busway support hanger", u["tag"],
                          "Busway Support", None, rect(u["x1"] - u["x0"], u["y1"] - u["y0"]),
                          u["z0"], u["z1"] - u["z0"], cx, cy, 0.0,
                          description="Busway support hanger, access floor soffit to busway top")
        w.add_pset(obj, "Pset_DCM_Common", dict(
            Tag=u["tag"], ElementClass="IfcBuildingElementProxy", ObjectType="Busway Support",
            DrawingRef="A-602/E-101"))
        w.add_pset(obj, "Pset_DCM_Support", dict(
            HostSegment=u["host"], SupportType="Busway Support Post",
            BaseElevation_mm=round(u["z0"], 1), TopElevation_mm=round(u["z1"], 1),
            MaxSpacing_mm=BUS_SUPPORT_MAX,
            SpacingProvided_mm=round(diag["busway_max_unsupported_span_mm"], 1)))

    # ---------------- drops / terminations --------------------------------------------
    for d in drops:
        cx, cy = (d["x0"] + d["x1"]) / 2.0, (d["y0"] + d["y1"]) / 2.0
        obj = w.add_solid("IfcBuildingElementProxy", d["obj"], d["tag"], d["obj"], None,
                          rect(d["x1"] - d["x0"], d["y1"] - d["y0"]), d["z0"],
                          d["z1"] - d["z0"], cx, cy, 0.0, description=d["note"])
        w.add_pset(obj, "Pset_DCM_Common", dict(
            Tag=d["tag"], ElementClass="IfcBuildingElementProxy", ObjectType=d["obj"],
            DrawingRef="M-101/E-101/A-101"))
        w.add_pset(obj, "Pset_DCM_Drop", dict(
            Service=d["service"], DropType=d["kind"], Serves=d["serves"],
            X_mm=round(cx, 1), Y_mm=round(cy, 1),
            BottomElevation_mm=round(d["z0"], 1), TopElevation_mm=round(d["z1"], 1),
            Note=d["note"]))

    # ---------------- model level summary psets on the storey -------------------------
    w.add_pset(w.storey, "Pset_DCM_ServiceSummary", dict(
        TrayUnderFloor_mm=diag["split"]["TRAY"]["underfloor_mm"],
        TrayOverhead_mm=diag["split"]["TRAY"]["overhead_mm"],
        BuswayUnderFloor_mm=diag["split"]["BUSWAY"]["underfloor_mm"],
        BuswayOverhead_mm=diag["split"]["BUSWAY"]["overhead_mm"],
        CHWUnderFloor_mm=diag["split"]["CHW"]["underfloor_mm"],
        CHWOverhead_mm=diag["split"]["CHW"]["overhead_mm"],
        TrayLength_mm=diag["split"]["TRAY"]["total_mm"],
        BuswayLength_mm=diag["split"]["BUSWAY"]["total_mm"],
        CHWLength_mm=diag["split"]["CHW"]["total_mm"],
        UnderFloorPathwayZone="%g..%g" % (SLAB_TOP_Z, PANEL_ZONE_TOP),
        OverheadPathwayZone="none - 460 standoff falls below the 2600 clear height",
        MinHeadClearanceCeiling_mm=diag["min_head_clearance_ceiling"],
        MinHeadClearanceInAisle_mm=diag["min_head_clearance_in_aisle"],
        MinTrayBuswaySeparation_mm=diag["tray_bus_min_sep"],
        BuswayMaxUnsupportedSpan_mm=diag["busway_max_unsupported_span_mm"],
        SprinklerHeadCount=len(layout["heads"]),
        RackCount=len(layout["racks"]),
        CrahCount=len(layout["crahs_inrow"]) + len(layout["crah_perim"]),
        PduCount=len(layout["pdus"]),
        ColumnCount=len(layout["columns"]),
        SupportCount=len(supports), DropCount=len(drops),
        ServiceEntry="X=0, Y=12500 (west wall), entries marked on M-101 / E-101"))

    w.finish(out_path)
    return w


# --------------------------------------------------------------------------------------
# 8.  reconciliation log
# --------------------------------------------------------------------------------------

def reconciliation(layout, segs, diag):
    return {
        "sheet_set": ["A-101", "A-301", "A-601", "A-602", "M-101", "E-101", "F-101"],
        "units": "millimetres, +X east, +Y north, finished floor = 0",
        "entries": [
            {"sheet": "A-101", "note": "ROOM OUTLINE 27000 x 24000, L-shaped, NE corner cut "
                                       "(no slab beyond 18600 east / 15600 north)",
             "value": "27000 x 24000", "applied": "room outline polygon; all elements clipped to it"},
            {"sheet": "A-101", "note": "STRUCTURAL GRID - DIMENSIONS TO COLUMN CENTRES",
             "value": "7050 / 7200 / 7200 both ways, column 600 x 600",
             "applied": "8 columns at (7050|14250|21450) x (7050|14250|21450), (21450,21450) "
                        "falls in the cut-out; full clear height 0..3050"},
            {"sheet": "A-101", "note": "ACCESS FLOOR TILE GRID 600, address = tile of the "
                                       "element SW corner",
             "value": "600 mm", "applied": "every row starts on the tile grid at x=1800 (tile D) "
                                           "and the cross aisle re-registers it at x=12600; 17 "
                                           "racks sit 200 mm off tile east of an 800 mm "
                                           "distributor bay, exactly as A-101 draws them"},
            {"sheet": "A-101", "note": "STRUCTURAL GRID 7200 IS 150 mm OFF THE 600 TILE GRID "
                                       "(column centres 7050/14250/21450 vs tile lines "
                                       "7200/14400/21600)",
             "value": "150 mm offset", "applied": "coordinator's resolution: the tile grid wins "
                                                  "for the fit-out (rows set out on tiles), the "
                                                  "columns win for structure - the 600 sq columns "
                                                  "are modelled at grid centres and every column "
                                                  "falls in an aisle (y 6750..7350, 13950..14550, "
                                                  "21150..21750) so no cabinet, CRAH or PDU "
                                                  "footprint touches one; the CAC-BC roof is "
                                                  "split into two panels on the column at "
                                                  "x 6750..7350; no service is routed above FF "
                                                  "so nothing clashes with a column"},
            {"sheet": "A-101", "note": "CROSS AISLE - east edge common to every row",
             "value": "east edge 12600", "applied": "row bay accumulation re-registers every row; "
                                                    "CA west edges A 11000, B 11200, C 10800, D 11200"},
            {"sheet": "A-101", "note": "WEST SERVICE STRIP - carries the service trunks and risers",
             "value": "x 0..1800", "applied": "tray spine at x=%.0f, CHW spine at x=%.0f, busway spine at x=%.0f"
                        % (SPINE_X_TRAY_PIPE, SPINE_X_PIPE, SPINE_X_BUS)},
            {"sheet": "A-101", "note": "PDU line - working space per NFPA 70 110.26(A)",
             "value": "900 FRONT", "applied": "recorded in Pset_DCM_PDU; PDUs face along their row"},
            {"sheet": "A-101", "note": "AREA RESERVED FOR FUTURE CABINET ROWS - DO NOT MODEL",
             "value": "-", "applied": "not modelled"},
            {"sheet": "A-301", "note": "SECTION 1 - slab -600, access floor 35, soffit +3050, "
                                       "clear height 2600, deflector 25.4 below soffit",
             "value": "-600 / 35 / 3050 / 2600 / 3025",
             "applied": "access floor slab -35..0; 2600 clear height enforced (no service above "
                        "finished floor); deflector plane 3025"},
            {"sheet": "A-301", "note": "3/A-301 in-aisle sprinkler deflector hung from the "
                                       "containment roof soffit",
             "value": "1890", "applied": "10 in-aisle heads at 1890, 460 clear below deflector kept"},
            {"sheet": "A-601", "note": "CABINET SCHEDULE - depths, RU, height, front faces, "
                                       "bay sequences",
             "value": "C1 600x1200, C2 600x1070, N1 800x1200, N2 800x1070, 2000 high, 42 RU",
             "applied": "94 racks placed by accumulation from the west end of each row; faces "
                        "A/C SOUTH, B/D NORTH"},
            {"sheet": "A-601", "note": "CRAH SCHEDULE - perimeter 1200x900 x4 NORTH, in-row "
                                       "600x1070 (B/D) and 600x1200 (A/C)",
             "value": "4 perimeter + 12 in-row", "applied": "all 16 placed; CHW serves each"},
            {"sheet": "A-601", "note": "PDU SCHEDULE - 762x813, 1959 high, 225 kVA, front flush "
                                       "with its row front",
             "value": "762 x 813 x 1959", "applied": "4 PDUs at tiles AN05/AM10/AL14/AO19"},
            {"sheet": "A-602", "note": "CT-1 TELECOM CABLE TRAY/LADDER", "value": "683 x 127",
             "applied": "tray section 683 x 127, tier %.0f..%.0f (top tier, hung off the "
                        "pedestals)" % (TRAY_Z0, TRAY_TOP)},
            {"sheet": "A-602", "note": "BW-1 POWER BUSWAY", "value": "128 x 147, SUPPORT AT 1500 MAX",
             "applied": "busway section 128 x 147, tier %.0f..%.0f; supports at 1400 centres "
                        "(max unsupported span %.0f mm)"
                        % (BUS_Z0, BUS_TOP, diag["busway_max_unsupported_span_mm"])},
            {"sheet": "A-602", "note": "CHW-1 CHILLED WATER STEEL PIPE DN100",
             "value": "OD 114.3, INSULATE 25 MIN",
             "applied": "pipe modelled at the insulated size %.1f x %.1f (25 mm insulation counted "
                        "in the clash check), tier %.1f..%.1f" % (CHW_W, CHW_W, CHW_Z0, CHW_TOP)},
            {"sheet": "A-602", "note": "SEPARATION / SUPPORT - 300 FROM POWER",
             "value": "300 mm", "applied": "tray and busway kept >= %.0f mm apart on at least one "
                                           "axis at every pair" % diag["tray_bus_min_sep"]},
            {"sheet": "A-602", "note": "COLD-AISLE CONTAINMENT CAC-BC - ROWS B/C, 4 ROOF PANELS, "
                                       "ROOF WIDTH 1530, THICKNESS 55.5, UNDERSIDE 2000, 4 END "
                                       "DOORS 60 x 2055.5",
             "value": "1530 x 55.5 @ 2000 underside; doors 60 x 2055.5",
             "applied": "roof = 1330 aisle + 100 overhang each side, y 6370..7900, 2 segments x "
                        "2 panels, 4 end doors; fixed obstruction - no service above FF"},
            {"sheet": "A-602", "note": "GENERAL CONSTRUCTION DATA - minimum clear height 2600, "
                                       "sprinkler standoff 460, under-floor pathway zone 545",
             "value": "2600 / 460 / -600..-55",
             "applied": "460 standoff zone (2565..3025) falls below the 2600 clear height, so "
                        "A-602 detail 4 allows no overhead pathway zone: all three services are "
                        "routed in the under-floor pathway zone -600..-55"},
            {"sheet": "M-101", "note": "CHW service entry at the west wall", "value": "X=0, Y=12500",
             "applied": "CHW entry stub at y=12500 (touches the entry within 270 mm)"},
            {"sheet": "E-101", "note": "TELECOM / POWER service entry at the west wall",
             "value": "X=0, Y=12500",
             "applied": "tray entry stub at y=%.0f and busway entry stub at y=%.0f, both off the "
                        "same west-wall entry (within %.0f mm of the point X=0, Y=%.0f); the "
                        "stubs are 374 mm apart on Y so the 300 mm tray/power separation holds"
                        % (ENTRY_Y_TRAY_PIPE, ENTRY_Y_BUS,
                           max(abs(ENTRY_Y_TRAY_PIPE - ENTRY[1]), abs(ENTRY_Y_BUS - ENTRY[1])),
                           ENTRY[1])},
            {"sheet": "F-101", "note": "94 CEILING HEADS + 10 IN-AISLE HEADS on a 2500 grid "
                                       "(head relocated clear of structure)",
             "value": "110 grid points - 16 outside the room + 7 relocated = 94; 10 in-aisle",
             "applied": "104 heads modelled at the drawn positions"},
            {"sheet": "F-101", "note": "COVERAGE CHECK - spacing 4600 max, area 20.9 m2 max, "
                                       "from wall 2300 max",
             "value": "2500 grid", "applied": "informational - no service is routed at ceiling "
                                              "level so no added heads are required"},
            {"sheet": "F-101", "note": "note 5 - MAINTAIN 460 MM CLEAR BELOW EVERY DEFLECTOR, "
                                       "NOTHING MAY BE ROUTED INSIDE THAT ZONE",
             "value": "460", "applied": "min clearance below a ceiling deflector = "
                                        "%.0f mm; below an in-aisle deflector = %.0f mm"
                                        % (diag["min_head_clearance_ceiling"] or 0,
                                           diag["min_head_clearance_in_aisle"] or 0)},
            {"sheet": "F-101", "note": "note 7 - NO SPRINKLERS BELOW THE ACCESS FLOOR",
             "value": "-", "applied": "all 104 heads are at ceiling or containment roof level"},
        ],
        "results": {
            "service_lengths_mm": diag["split"],
            "elevation_bands_mm": diag["bands"],
            "min_tray_busway_separation_mm": diag["tray_bus_min_sep"],
            "busway_max_unsupported_span_mm": diag["busway_max_unsupported_span_mm"],
            "supports": diag["n_supports"],
            "drops": diag["n_drops"],
            "min_head_clearance_ceiling_mm": diag["min_head_clearance_ceiling"],
            "min_head_clearance_in_aisle_mm": diag["min_head_clearance_in_aisle"],
            "pdu_dedicated_space": diag["pdus"],
            "tray_busway_pair_separation_mm": dict(diag["tray_bus_pairs"]),
            "sprinkler_head_clearances_mm": [
                {"head": h["tag"], "kind": h["kind"], "deflector_mm": h["z"],
                 "headroom_below_deflector_mm": h["clearance_mm"],
                 "services_under": h["services_over"]} for h in diag["heads"]],
        },
    }


# --------------------------------------------------------------------------------------
# 9.  main
# --------------------------------------------------------------------------------------

def main():
    out_path = sys.argv[1] if len(sys.argv) > 1 else "output/model.ifc"
    out_dir = os.path.dirname(os.path.abspath(out_path))
    if out_dir and not os.path.isdir(out_dir):
        os.makedirs(out_dir)

    layout = build_layout()
    segs, supports = build_routes()
    drops = build_drops(layout)
    diag = compute_diagnostics(layout, segs, drops, supports)
    clashes, cov = self_check(layout, segs, drops, supports)

    build_ifc(layout, segs, supports, drops, diag, out_path)

    rec = reconciliation(layout, segs, diag)
    rec["self_check"] = {
        "clashes": len(clashes),
        "clash_list": [list(map(str, c)) for c in clashes[:20]],
        "row_coverage_pct": {"%s-%s" % k: round(v, 1) for k, v in cov.items()},
    }
    with open(os.path.join(out_dir, "reconciliation.json"), "w") as fh:
        json.dump(rec, fh, indent=2, default=str)

    print("wrote %s" % out_path)
    print("  racks=%d crah=%d pdu=%d columns=%d heads=%d" % (
        len(layout["racks"]), len(layout["crahs_inrow"]) + len(layout["crah_perim"]),
        len(layout["pdus"]), len(layout["columns"]), len(layout["heads"])))
    print("  service lengths mm: tray=%.0f busway=%.0f chw=%.0f" % (
        diag["split"]["TRAY"]["total_mm"], diag["split"]["BUSWAY"]["total_mm"],
        diag["split"]["CHW"]["total_mm"]))
    print("  min head clearance: ceiling=%s in-aisle=%s" % (
        diag["min_head_clearance_ceiling"], diag["min_head_clearance_in_aisle"]))
    print("  min tray/busway separation mm: %.1f" % diag["tray_bus_min_sep"])
    print("  busway max unsupported span mm: %.1f (%d supports)" % (
        diag["busway_max_unsupported_span_mm"], diag["n_supports"]))
    print("  drops: %d" % diag["n_drops"])
    print("  self-check clashes: %d" % len(clashes))
    for c in clashes[:10]:
        print("    CLASH", c)
    print("  row coverage %:")
    for k in sorted(cov):
        print("    %-12s %.1f" % ("%s-%s" % k, cov[k]))


if __name__ == "__main__":
    main()
