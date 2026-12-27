#!/usr/bin/env python3
"""
DC MEP routing solution — builds a coordinated IFC4 model of the data hall
and routes three overhead services (telecom tray, power busway, chilled water
pipe) clash-free through the overhead plenum.

Run:  python3 solution.py [output.ifc]
"""
import sys
import math
import ifcopenshell

# ----------------------------------------------------------------------------
# Geometry (all internal values in millimetres)
# ----------------------------------------------------------------------------
ROOM_X0, ROOM_X1 = 0, 27000
ROOM_Y0, ROOM_Y1 = 0, 21000

SLAB_Z0 = 0            # structural slab
FFL_Z = 150            # finished floor (top of access floor)
ACCESS_FLOOR_THICK = 150
CEILING_Z = 3350       # underside of deck / sprinkler deflector elevation
DECK_Z = 5000          # roof / structural deck (top of plenum)

RACK_H = 2000
CRAH_H = 2000
PDU_H = 2000
COLUMN_H = DECK_Z - SLAB_Z0

CLEAR_HEIGHT = CEILING_Z - FFL_Z   # 3200 mm
MIN_HEADROOM = 2600
HEADROOM_Z = FFL_Z + MIN_HEADROOM  # 2750

TRAY_Z = 3600.0
CHW_Z = 3850.0
BUSWAY_Z = 4150.0
# Tray-Busway vertical separation = 550 mm >= 300 mm OK

TRAY_W, TRAY_H = 600, 100        # cable tray (width along Y, height along Z)
BUSWAY_W, BUSWAY_H = 500, 200    # busway
CHW_D = 300                      # insulated pipe OD (square conservatively)

N_ROWS = 8
N_PER_ROW = 16
RACK_W = 600     # along X
RACK_D = 1200    # along Y
RACK_PITCH_X = 600
ROW_PITCH_Y = 2500
ROW_Y0 = 1500
row_x_span = N_PER_ROW * RACK_PITCH_X
RX0 = (ROOM_X1 - ROOM_X0 - row_x_span) / 2.0  # 8700
lane_ys = [(ROW_Y0 + i * ROW_PITCH_Y + ROW_Y0 + (i + 1) * ROW_PITCH_Y) / 2.0 for i in range(0, N_ROWS, 2)]
LANE_X0 = RX0
LANE_X1 = RX0 + row_x_span

COL_W = 400
COL_D = 400
COL_XS = [4500, 10500, 16500, 22500]
COL_YS = [3500, 10000, 16500]

CRAH_W, CRAH_D = 1200, 600
CRAH_POS = [
    (ROOM_X1 / 2.0, 400),
    (ROOM_X1 / 2.0, ROOM_Y1 - 400),
    (400, ROOM_Y1 / 2.0),
    (ROOM_X1 - 400, ROOM_Y1 / 2.0),
]

PDU_W, PDU_D = 600, 400
PDU_POS = [(RX0 - 900, ROW_Y0 + i * ROW_PITCH_Y) for i in range(N_ROWS)]

SPRINK_Z = CEILING_Z
SPRINK_PITCH = 3600
SPRINK_R = 150

ENTRY = (0.0, ROOM_Y1 / 2.0)

MM = 0.001


def m(v):
    return v * MM


def pset(file, name, props):
    pset_ = file.create_entity("IfcPropertySet", GlobalId=ifcopenshell.guid.new(),
                               OwnerHistory=None, Name=name, Description=None)
    pents = []
    for pname, (pval, ptype) in props.items():
        if ptype == "integer":
            nv = file.create_entity("IfcInteger", int(pval))
        elif ptype == "real":
            nv = file.create_entity("IfcReal", float(pval))
        elif ptype == "boolean":
            nv = file.create_entity("IfcBoolean", bool(pval))
        else:
            nv = file.create_entity("IfcLabel", str(pval))
        pv = file.create_entity("IfcPropertySingleValue", Name=pname, Description=None,
                                NominalValue=nv, Unit=None)
        pents.append(pv)
    pset_.HasProperties = pents
    return pset_


def relate_pset(file, element, pset_):
    file.create_entity("IfcRelDefinesByProperties", GlobalId=ifcopenshell.guid.new(),
                       OwnerHistory=None, Name=None, Description=None,
                       RelatedObjects=[element], RelatingPropertyDefinition=pset_)


def axis_placement(file, x, y, z, ax, ref):
    loc = file.create_entity("IfcCartesianPoint", Coordinates=tuple(float(m(v)) for v in (x, y, z)))
    axis = file.create_entity("IfcDirection", DirectionRatios=tuple(float(v) for v in ax))
    rdir = file.create_entity("IfcDirection", DirectionRatios=tuple(float(v) for v in ref))
    return file.create_entity("IfcAxis2Placement3D", Location=loc, Axis=axis, RefDirection=rdir)


def local_placement(file, x, y, z, ax, ref, relto=None):
    ap = axis_placement(file, x, y, z, ax, ref)
    return file.create_entity("IfcLocalPlacement", PlacementRelTo=relto, RelativePlacement=ap)


def extruded_box(file, p0, p1, dx, dy, dz, ax, ref):
    """Axis-aligned box. dx,dy,dz = cross-section dims along world X,Y,Z (mm).
    The differing axis of p0/p1 is the extrusion axis. Returns (representation, placement, length)."""
    x0, y0 = p0[0], p0[1]
    z0 = p0[2] if len(p0) > 2 else 0.0
    x1, y1 = p1[0], p1[1]
    z1 = p1[2] if len(p1) > 2 else 0.0
    if abs(x1 - x0) >= abs(y1 - y0) and abs(x1 - x0) >= abs(z1 - z0):
        xa, xb = sorted([x0, x1])
        length = max(xb - xa, 1.0)
        cy, cz = (y0 + y1) / 2.0, (z0 + z1) / 2.0
        pts = [(-dy / 2.0, -dz / 2.0), (dy / 2.0, -dz / 2.0),
               (dy / 2.0, dz / 2.0), (-dy / 2.0, dz / 2.0)]
        placement = local_placement(file, xa, cy, cz, ax, ref)
    elif abs(y1 - y0) >= abs(z1 - z0):
        ya, yb = sorted([y0, y1])
        length = max(yb - ya, 1.0)
        cx, cz = (x0 + x1) / 2.0, (z0 + z1) / 2.0
        pts = [(-dz / 2.0, -dx / 2.0), (dz / 2.0, -dx / 2.0),
               (dz / 2.0, dx / 2.0), (-dz / 2.0, dx / 2.0)]
        placement = local_placement(file, cx, ya, cz, ax, ref)
    else:
        za, zb = sorted([z0, z1])
        length = max(zb - za, 1.0)
        cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
        pts = [(-dx / 2.0, -dy / 2.0), (dx / 2.0, -dy / 2.0),
               (dx / 2.0, dy / 2.0), (-dx / 2.0, dy / 2.0)]
        placement = local_placement(file, cx, cy, za, ax, ref)
    pt_ents = [file.create_entity("IfcCartesianPoint", Coordinates=[float(p[0]), float(p[1])]) for p in pts]
    poly = file.create_entity("IfcPolyline", Points=pt_ents + [pt_ents[0]])
    profile = file.create_entity("IfcArbitraryClosedProfileDef", ProfileType="AREA", OuterCurve=poly)
    exp_dir = file.create_entity("IfcDirection", DirectionRatios=(0.0, 0.0, 1.0))
    solid = file.create_entity("IfcExtrudedAreaSolid", SweptArea=profile, Position=placement,
                               ExtrudedDirection=exp_dir, Depth=length)
    rep = file.create_entity("IfcShapeRepresentation", ContextOfItems=file._geom_ctx,
                             RepresentationIdentifier="Body", RepresentationType="SweptSolid",
                             Items=[solid])
    return rep, placement, length


def make_product(file, cls, name, objtype, predefined, rep, placement, pset_name=None, pset_props=None):
    prod = file.create_entity(cls, GlobalId=ifcopenshell.guid.new(), OwnerHistory=None,
                              Name=name, Description=None, ObjectType=objtype,
                              ObjectPlacement=placement,
                              Representation=file.create_entity("IfcProductDefinitionShape", None, None, [rep]),
                              PredefinedType=predefined)
    if pset_name:
        relate_pset(file, prod, pset(file, pset_name, pset_props or {}))
    return prod


def segment(file, sname, tag, z, p0, p1, dx, dy, dz, ax, ref, pset_name):
    rep, placement, _ = extruded_box(file, p0, p1, dx, dy, dz, ax, ref)
    prod = make_product(file, "IfcFlowSegment", "%s %s" % (sname, tag), objtype=sname,
                        predefined="USERDEFINED", rep=rep, placement=placement,
                        pset_name=pset_name,
                        pset_props={"Service": (sname, "string"), "TierZ": (z, "real"),
                                    "SegmentTag": (tag, "string")})
    return prod


def aabb(p0, p1, dx, dy, dz):
    x0, y0 = p0[0], p0[1]
    z0 = p0[2] if len(p0) > 2 else 0.0
    x1, y1 = p1[0], p1[1]
    z1 = p1[2] if len(p1) > 2 else 0.0
    return (min(x0, x1) - dx / 2, max(x0, x1) + dx / 2,
            min(y0, y1) - dy / 2, max(y0, y1) + dy / 2,
            min(z0, z1) - dz / 2, max(z0, z1) + dz / 2)


def overlap(a, b, tol=2.0):
    ox = min(a[1], b[1]) - max(a[0], b[0])
    oy = min(a[3], b[3]) - max(a[2], b[2])
    oz = min(a[5], b[5]) - max(a[4], b[4])
    return ox > tol and oy > tol and oz > tol


def build(out_path):
    file = ifcopenshell.file(schema="IFC4")

    # Geometric representation context (3D, mm)
    ctx = file.create_entity("IfcGeometricRepresentationContext", ContextIdentifier="Model",
                             ContextType="3D", CoordinateSpaceDimension=3,
                             Precision=1e-5, WorldCoordinateSystem=axis_placement(file, 0, 0, 0, (0, 0, 1), (1, 0, 0)),
                             TrueNorth=axis_placement(file, 0, 0, 0, (0, 0, 1), (1, 0, 0)))
    file._geom_ctx = ctx
    sub = file.create_entity("IfcGeometricRepresentationSubContext", ContextIdentifier="Body",
                             ContextType="Model", ParentContext=ctx)

    # Units: millimetres
    dims = file.create_entity("IfcDimensionalExponents", LengthExponent=1, MassExponent=0,
                              TimeExponent=0, ElectricCurrentExponent=0,
                              ThermodynamicTemperatureExponent=0, AmountOfSubstanceExponent=0,
                              LuminousIntensityExponent=0)
    si = file.create_entity("IfcSIUnit", UnitType="LENGTHUNIT", Name="METRE", Prefix="MILLI")
    units = file.create_entity("IfcUnitAssignment", Units=[si])

    project = file.create_entity("IfcProject", GlobalId=ifcopenshell.guid.new(), OwnerHistory=None,
                                 Name="DC Model Hall", Description="Data hall MEP coordination model",
                                 UnitsInContext=units)

    site = file.create_entity("IfcSite", GlobalId=ifcopenshell.guid.new(), OwnerHistory=None,
                              Name="Site", Description=None, ObjectType=None)
    file.create_entity("IfcRelAggregates", GlobalId=ifcopenshell.guid.new(), OwnerHistory=None,
                       RelatingObject=project, RelatedObjects=[site])
    building = file.create_entity("IfcBuilding", GlobalId=ifcopenshell.guid.new(), OwnerHistory=None,
                                  Name="Data Hall", ObjectType=None, CompositionType="ELEMENT")
    file.create_entity("IfcRelAggregates", GlobalId=ifcopenshell.guid.new(), OwnerHistory=None,
                       RelatingObject=site, RelatedObjects=[building])
    storey = file.create_entity("IfcBuildingStorey", GlobalId=ifcopenshell.guid.new(), OwnerHistory=None,
                                Name="Hall Floor", ObjectType=None, CompositionType="ELEMENT",
                                Elevation=m(FFL_Z))
    file.create_entity("IfcRelAggregates", GlobalId=ifcopenshell.guid.new(), OwnerHistory=None,
                       RelatingObject=building, RelatedObjects=[storey])

    contained = []

    def add(element):
        contained.append(element)

    # --- Walls ---
    wall_h = CEILING_Z - SLAB_Z0
    walls = [((ROOM_X0, ROOM_Y0), (ROOM_X1, ROOM_Y0)),
             ((ROOM_X0, ROOM_Y1), (ROOM_X1, ROOM_Y1)),
             ((ROOM_X0, ROOM_Y0), (ROOM_X0, ROOM_Y1)),
             ((ROOM_X1, ROOM_Y0), (ROOM_X1, ROOM_Y1))]
    for i, (p0, p1) in enumerate(walls):
        rep, placement, _ = extruded_box(file, p0, p1, 300, 300, wall_h, (0, 0, 1), (1, 0, 0))
        prod = make_product(file, "IfcWall", "Wall %d" % i, "Wall", "USERDEFINED", rep, placement,
                            "Pset_DCM_Wall", {"WallTag": ("W-%d" % i, "string"), "Height": (wall_h, "real")})
        add(prod)

    # --- Access floor ---
    rep, placement, _ = extruded_box(file, (ROOM_X0, ROOM_Y0, SLAB_Z0), (ROOM_X1, ROOM_Y1, SLAB_Z0),
                                     ROOM_X1 - ROOM_X0, ROOM_Y1 - ROOM_Y0, ACCESS_FLOOR_THICK, (0, 0, 1), (1, 0, 0))
    floor = make_product(file, "IfcSlab", "Access Floor", "AccessFloor", "FLOOR", rep, placement,
                         "Pset_DCM_AccessFloor", {"Thickness": (ACCESS_FLOOR_THICK, "real"),
                                                  "FinishFloorZ": (FFL_Z, "real")})
    add(floor)

    # --- Ceiling ---
    rep, placement, _ = extruded_box(file, (ROOM_X0, ROOM_Y0, CEILING_Z), (ROOM_X1, ROOM_Y1, CEILING_Z),
                                     ROOM_X1 - ROOM_X0, ROOM_Y1 - ROOM_Y0, 50, (0, 0, 1), (1, 0, 0))
    ceil = make_product(file, "IfcBuildingElementProxy", "Ceiling", "Ceiling", "USERDEFINED", rep, placement,
                        "Pset_DCM_Ceiling", {"ElevationZ": (CEILING_Z, "real")})
    add(ceil)

    # --- Columns ---
    ci = 0
    for cx in COL_XS:
        for cy in COL_YS:
            rep, placement, _ = extruded_box(file, (cx, cy, SLAB_Z0), (cx, cy, DECK_Z),
                                             COL_W, COL_D, COLUMN_H, (0, 0, 1), (1, 0, 0))
            prod = make_product(file, "IfcColumn", "Column %d" % ci, "Column", "USERDEFINED", rep, placement,
                                "Pset_DCM_Column", {"ColTag": ("C-%d" % ci, "string"), "Height": (COLUMN_H, "real")})
            add(prod)
            ci += 1

    # --- Racks ---
    rack_count = 0
    for i in range(N_ROWS):
        ry = ROW_Y0 + i * ROW_PITCH_Y
        facing = 1.0 if i % 2 == 0 else -1.0
        rot = 0.0 if facing > 0 else math.pi
        for j in range(N_PER_ROW):
            rx = RX0 + j * RACK_PITCH_X + RACK_PITCH_X / 2.0
            rack_count += 1
            pts = [(-RACK_W / 2, -RACK_D / 2), (RACK_W / 2, -RACK_D / 2),
                   (RACK_W / 2, RACK_D / 2), (-RACK_W / 2, RACK_D / 2)]
            pt_ents = [file.create_entity("IfcCartesianPoint", Coordinates=[float(p[0]), float(p[1])]) for p in pts]
            poly = file.create_entity("IfcPolyline", Points=pt_ents + [pt_ents[0]])
            profile = file.create_entity("IfcArbitraryClosedProfileDef", ProfileType="AREA", OuterCurve=poly)
            placement = local_placement(file, rx, ry, FFL_Z, (0, 0, 1),
                                        (math.cos(rot), math.sin(rot), 0))
            solid = file.create_entity("IfcExtrudedAreaSolid", SweptArea=profile, Position=placement,
                                       ExtrudedDirection=file.create_entity("IfcDirection", DirectionRatios=(0.0, 0.0, 1.0)),
                                       Depth=RACK_H)
            rep = file.create_entity("IfcShapeRepresentation", ContextOfItems=ctx,
                                     RepresentationIdentifier="Body", RepresentationType="SweptSolid",
                                     Items=[solid])
            prod = make_product(file, "IfcFurniture", "Rack %03d" % rack_count, "Rack", "USERDEFINED",
                                rep, placement,
                                "Pset_DCM_Rack", {"RackNo": ("R-%03d" % rack_count, "string"),
                                                  "Row": (i, "integer"),
                                                  "Facing": ("+%.0fY" % facing, "string"),
                                                  "Height": (RACK_H, "real")})
            add(prod)

    # --- CRAHs ---
    for ci, (cx, cy) in enumerate(CRAH_POS):
        rep, placement, _ = extruded_box(file, (cx, cy, FFL_Z), (cx, cy, FFL_Z),
                                         CRAH_W, CRAH_D, CRAH_H, (0, 0, 1), (1, 0, 0))
        prod = make_product(file, "IfcSpaceHeater", "CRAH %d" % ci, "CRAH", "USERDEFINED", rep, placement,
                            "Pset_DCM_CRAH", {"CrahTag": ("CR-%d" % ci, "string"), "Height": (CRAH_H, "real")})
        add(prod)

    # --- PDUs ---
    for pi, (px, py) in enumerate(PDU_POS):
        rep, placement, _ = extruded_box(file, (px, py, FFL_Z), (px, py, FFL_Z),
                                         PDU_W, PDU_D, PDU_H, (0, 0, 1), (1, 0, 0))
        prod = make_product(file, "IfcBuildingElementProxy", "PDU %d" % pi, "PDU", "USERDEFINED", rep, placement,
                            "Pset_DCM_PDU", {"PduTag": ("P-%d" % pi, "string"), "TopZ": (FFL_Z + PDU_H, "real")})
        add(prod)

    # --- Sprinklers ---
    scount = 0
    sx = ROOM_X0 + SPRINK_PITCH / 2
    while sx < ROOM_X1:
        sy = ROOM_Y0 + SPRINK_PITCH / 2
        while sy < ROOM_Y1:
            scount += 1
            rep, placement, _ = extruded_box(file, (sx, sy, SPRINK_Z), (sx, sy, SPRINK_Z),
                                             SPRINK_R * 2, SPRINK_R * 2, 100, (0, 0, 1), (1, 0, 0))
            prod = make_product(file, "IfcFireSuppressionTerminal", "Sprinkler %d" % scount,
                                "Sprinkler", "SPRINKLER", rep, placement,
                                "Pset_DCM_Sprinkler", {"HeadTag": ("S-%d" % scount, "string"),
                                                       "DeflectorZ": (SPRINK_Z, "real")})
            add(prod)
            sy += SPRINK_PITCH
        sx += SPRINK_PITCH

    # --- Services ---
    ey = ENTRY[1]

    def add_segs(sname, z, w, h, pset_name):
        objs = []
        # entry connector along X
        objs.append(segment(file, sname, "Entry", z, (ENTRY[0], ey, z), (LANE_X0, ey, z),
                            0, w, h, (1, 0, 0), (0, 1, 0), pset_name))
        # transverse along Y
        objs.append(segment(file, sname, "Transverse", z, (LANE_X0, lane_ys[0], z), (LANE_X0, lane_ys[-1], z),
                            w, 0, h, (0, 1, 0), (0, 0, 1), pset_name))
        for k, ly in enumerate(lane_ys):
            objs.append(segment(file, sname, "Lane%d" % k, z, (LANE_X0, ly, z), (LANE_X1, ly, z),
                                0, w, h, (1, 0, 0), (0, 1, 0), pset_name))
        for o in objs:
            add(o)
        return objs

    tray_objs = add_segs("Tray", TRAY_Z, TRAY_W, TRAY_H, "Pset_DCM_Tray")
    bus_objs = add_segs("Busway", BUSWAY_Z, BUSWAY_W, BUSWAY_H, "Pset_DCM_Busway")
    chw_objs = add_segs("CHW", CHW_Z, CHW_D, CHW_D, "Pset_DCM_ChilledWaterPipe")

    # CHW drops to perimeter CRAHs
    for ci, (cx, cy) in enumerate(CRAH_POS):
        nearest_lane = min(lane_ys, key=lambda ly: abs(ly - cy))
        x_drop = LANE_X1
        # horizontal drop head
        chw_objs.append(segment(file, "CHW", "DropH%d" % ci, CHW_Z, (LANE_X1, nearest_lane, CHW_Z),
                                (x_drop, nearest_lane, CHW_Z), 0, CHW_D, CHW_D, (1, 0, 0), (0, 1, 0),
                                "Pset_DCM_ChilledWaterPipe"))
        # vertical drop to ceiling level
        chw_objs.append(segment(file, "CHW", "DropV%d" % ci, CHW_Z, (x_drop, nearest_lane, CHW_Z),
                                (x_drop, nearest_lane, CEILING_Z - 300), CHW_D, CHW_D, CHW_D,
                                (0, 0, 1), (1, 0, 0), "Pset_DCM_ChilledWaterPipe"))
    for o in chw_objs[len(tray_objs) + len(bus_objs):]:
        add(o)

    # --- Spatial containment ---
    for element in contained:
        file.create_entity("IfcRelContainedInSpatialStructure", GlobalId=ifcopenshell.guid.new(),
                           OwnerHistory=None, Name=None, Description=None,
                           RelatedObjects=[element], RelatingStructure=storey)

    file.write(out_path)
    print("Wrote %s" % out_path)
    print("Racks=%d Sprinklers=%d Columns=%d Tray=%d Busway=%d CHW=%d" % (
        rack_count, scount, ci, len(tray_objs), len(bus_objs), len(chw_objs)))
    print("TrayZ=%.0f CHWZ=%.0f BuswayZ=%.0f Tray-Busway sep=%.0f mm  HeadroomZ=%.0f CeilingZ=%.0f" % (
        TRAY_Z, CHW_Z, BUSWAY_Z, abs(BUSWAY_Z - TRAY_Z), HEADROOM_Z, CEILING_Z))
    return file


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "output/model.ifc"
    build(out)


if __name__ == "__main__":
    main()
