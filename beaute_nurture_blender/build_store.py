"""
Beaute & Nurture Retail Store Layout Builder for Blender 5.3+
Generates the complete 3D architectural cutaway, interior fixtures, products,
lighting rig, and 180-frame showcase animation, then saves beaute_nurture_store.blend.
"""

import math
import os
import random
import bpy
import bmesh
from mathutils import Euler, Matrix, Vector


OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))
BLEND_PATH = os.path.join(OUTPUT_DIR, "beaute_nurture_store.blend")
RENDERS_DIR = os.path.join(OUTPUT_DIR, "renders")


def clear_scene():
    """Remove all existing objects, meshes, materials, lights, and cameras."""
    bpy.ops.wm.read_factory_settings(use_empty=True)


def get_collection(name, parent=None):
    """Return existing collection or create a new one linked to parent/scene."""
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        if parent is None:
            bpy.context.scene.collection.children.link(col)
        else:
            parent.children.link(col)
    return col


def link_obj(obj, col):
    """Link object exclusively to the target collection."""
    for existing in list(obj.users_collection):
        existing.objects.unlink(obj)
    col.objects.link(obj)


# ---------------------------------------------------------------------------
# Material Factory
# ---------------------------------------------------------------------------

def make_principled_mat(
    name,
    color=(0.8, 0.8, 0.8, 1.0),
    roughness=0.5,
    metallic=0.0,
    emission_color=None,
    emission_strength=0.0,
    transmission=0.0,
    alpha=1.0,
    ior=1.45,
):
    """Create a clean Principled BSDF material compatible with Blender 5.3."""
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name=name)
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["IOR"].default_value = ior
    bsdf.inputs["Transmission Weight"].default_value = transmission
    bsdf.inputs["Alpha"].default_value = alpha
    if alpha < 1.0:
        mat.surface_render_method = "BLENDED"
    if emission_color is not None and emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = emission_color
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def make_oak_wood_mat(name="Mat_Oak_Wood", scale=4.0, roughness=0.38, plank_floor=False):
    """Create a procedural light-oak wood shader (plank or cabinet finish)."""
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name=name)
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links

    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = roughness

    tex_coord = nodes.new("ShaderNodeTexCoord")
    mapping = nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (scale, scale * 0.18, scale)

    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 7.5
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Distortion"].default_value = 1.1

    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.48, 0.34, 0.21, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (0.72, 0.57, 0.40, 1.0)

    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.04 if not plank_floor else 0.07

    links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])
    links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
    links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    if plank_floor:
        brick = nodes.new("ShaderNodeTexBrick")
        brick.offset = 0.5
        brick.inputs["Scale"].default_value = 4.5
        brick.inputs["Mortar Size"].default_value = 0.008
        brick.inputs["Mortar Smooth"].default_value = 0.1
        brick.inputs["Brick Width"].default_value = 1.2
        brick.inputs["Row Height"].default_value = 0.18
        brick.inputs["Color1"].default_value = (1.0, 1.0, 1.0, 1.0)
        brick.inputs["Color2"].default_value = (0.90, 0.88, 0.85, 1.0)
        brick.inputs["Mortar"].default_value = (0.35, 0.26, 0.18, 1.0)

        mix = nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 0.85

        links.new(tex_coord.outputs["Object"], brick.inputs["Vector"])
        links.new(ramp.outputs["Color"], mix.inputs["A"])
        links.new(brick.outputs["Color"], mix.inputs["B"])
        links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])

    return mat


def make_poster_mat(name, color_a, color_b, strength=1.7):
    """Create a glowing editorial gradient poster material for backlit lightboxes."""
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name=name)
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links

    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = 0.25
    bsdf.inputs["Emission Strength"].default_value = strength

    tc = nodes.new("ShaderNodeTexCoord")
    grad = nodes.new("ShaderNodeTexGradient")
    grad.gradient_type = "DIAGONAL"
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.15
    ramp.color_ramp.elements[0].color = color_a
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = color_b

    links.new(tc.outputs["Generated"], grad.inputs["Vector"])
    links.new(grad.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
    return mat


def build_materials():
    """Pre-create the shared palette of materials."""
    mats = {
        "oak_floor": make_oak_wood_mat("Mat_Oak_Floor", scale=1.8, roughness=0.28, plank_floor=True),
        "oak_wood": make_oak_wood_mat("Mat_Oak_Wood", scale=3.2, roughness=0.38, plank_floor=False),
        "burgundy": make_principled_mat("Mat_Burgundy_Facade", (0.18, 0.015, 0.038, 1.0), roughness=0.34),
        "cream_wall": make_principled_mat("Mat_Cream_Wall", (0.85, 0.80, 0.73, 1.0), roughness=0.78),
        "offwhite_shelf": make_principled_mat("Mat_OffWhite_Shelf", (0.94, 0.92, 0.89, 1.0), roughness=0.38),
        "mall_marble": make_principled_mat("Mat_Mall_Marble", (0.10, 0.11, 0.13, 1.0), roughness=0.18),
        "mall_tile": make_principled_mat("Mat_Mall_Tile", (0.78, 0.75, 0.70, 1.0), roughness=0.24),
        "sign_gold": make_principled_mat(
            "Mat_Signage_Gold",
            (0.96, 0.88, 0.72, 1.0),
            roughness=0.22,
            metallic=0.35,
            emission_color=(0.96, 0.88, 0.72, 1.0),
            emission_strength=0.40,
        ),
        "led_warm": make_principled_mat(
            "Mat_LED_Warm",
            (1.0, 0.96, 0.88, 1.0),
            roughness=0.1,
            emission_color=(1.0, 0.93, 0.80, 1.0),
            emission_strength=8.5,
        ),
        "backlit_white": make_principled_mat(
            "Mat_Backlit_White",
            (0.96, 0.94, 0.90, 1.0),
            roughness=0.35,
            emission_color=(1.0, 0.96, 0.90, 1.0),
            emission_strength=0.65,
        ),
        "mirror": make_principled_mat("Mat_Mirror", (0.90, 0.92, 0.94, 1.0), roughness=0.02, metallic=0.98),
        "glass": make_principled_mat(
            "Mat_Glass", (0.88, 0.94, 0.96, 1.0), roughness=0.06, transmission=0.0, alpha=0.14, ior=1.49
        ),
        "frosted_glass": make_principled_mat(
            "Mat_Frosted_Glass", (0.86, 0.89, 0.92, 1.0), roughness=0.25, transmission=0.0, alpha=0.38, ior=1.48
        ),
        "chrome": make_principled_mat("Mat_Chrome", (0.85, 0.86, 0.88, 1.0), roughness=0.16, metallic=0.96),
        "alum": make_principled_mat("Mat_Brushed_Alum", (0.68, 0.70, 0.72, 1.0), roughness=0.30, metallic=0.88),
        "charcoal": make_principled_mat("Mat_Charcoal", (0.12, 0.13, 0.15, 1.0), roughness=0.45),
        "door_grey": make_principled_mat("Mat_Door_Grey", (0.45, 0.44, 0.43, 1.0), roughness=0.55),
        "white_seat": make_principled_mat("Mat_White_Leather", (0.94, 0.93, 0.91, 1.0), roughness=0.36),
        "screen_ui": make_principled_mat(
            "Mat_Scale_Screen",
            (0.10, 0.35, 0.42, 1.0),
            roughness=0.15,
            emission_color=(0.35, 0.82, 0.90, 1.0),
            emission_strength=2.2,
        ),
        "promo_board": make_principled_mat("Mat_Promo_Board", (0.96, 0.93, 0.89, 1.0), roughness=0.45),
        "promo_accent": make_principled_mat("Mat_Promo_Accent", (0.45, 0.06, 0.12, 1.0), roughness=0.35),
        "wicker": make_principled_mat("Mat_Wicker", (0.58, 0.42, 0.26, 1.0), roughness=0.72),
    }

    # Backlit lightbox editorial poster variants (richer tones, controlled glow)
    poster_palettes = [
        ("poster_1", (0.92, 0.56, 0.54, 1.0), (0.68, 0.28, 0.32, 1.0)),
        ("poster_2", (0.90, 0.74, 0.52, 1.0), (0.66, 0.44, 0.28, 1.0)),
        ("poster_3", (0.64, 0.80, 0.68, 1.0), (0.32, 0.52, 0.40, 1.0)),
        ("poster_4", (0.86, 0.64, 0.74, 1.0), (0.52, 0.24, 0.38, 1.0)),
    ]
    for key, ca, cb in poster_palettes:
        mats[key] = make_poster_mat(f"Mat_{key}", ca, cb, strength=0.65)

    # Product materials (cosmetics + botanical skincare)
    product_colors = [
        ("prod_berry", (0.52, 0.12, 0.22, 1.0), 0.25, 0.0),
        ("prod_rose", (0.84, 0.54, 0.58, 1.0), 0.28, 0.0),
        ("prod_nude", (0.80, 0.62, 0.52, 1.0), 0.32, 0.0),
        ("prod_sage", (0.50, 0.66, 0.54, 1.0), 0.30, 0.0),
        ("prod_amber", (0.48, 0.24, 0.08, 1.0), 0.14, 0.0),
        ("prod_cream", (0.94, 0.90, 0.84, 1.0), 0.26, 0.0),
        ("prod_aqua", (0.58, 0.78, 0.82, 1.0), 0.22, 0.0),
        ("prod_gold", (0.82, 0.68, 0.38, 1.0), 0.20, 0.85),
        ("prod_black", (0.06, 0.06, 0.07, 1.0), 0.22, 0.0),
    ]
    for key, col, rough, met in product_colors:
        mats[key] = make_principled_mat(f"Mat_{key}", col, roughness=rough, metallic=met)

    return mats


# ---------------------------------------------------------------------------
# Geometry Primitives
# ---------------------------------------------------------------------------

def make_box(name, size, loc, mat, col, rot=(0.0, 0.0, 0.0), bevel=0.0):
    """Create a box of exact dimensions `size=(sx, sy, sz)` centered at `loc`."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    if mat is not None:
        obj.data.materials.append(mat)
    if bevel > 0.0:
        mod = obj.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 2
    col.objects.link(obj)
    return obj


def make_cylinder(name, radius, depth, loc, mat, col, rot=(0.0, 0.0, 0.0), verts=24):
    """Create a cylinder centered at `loc`."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=verts,
        radius1=radius,
        radius2=radius,
        depth=depth,
    )
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    if mat is not None:
        obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj


def make_empty(name, loc, col, rot=(0.0, 0.0, 0.0)):
    """Create an Empty object directly without bpy.ops."""
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = "PLAIN_AXES"
    obj.location = loc
    obj.rotation_euler = rot
    col.objects.link(obj)
    return obj


def parent_keep_world(child, parent):
    """Parent `child` to `parent` while preserving `child`'s world-space transform."""
    parent_mat = Matrix.Translation(parent.location) @ Euler(parent.rotation_euler, "XYZ").to_matrix().to_4x4()
    child.parent = parent
    child.matrix_parent_inverse = parent_mat.inverted()


def make_text(
    name,
    body,
    loc,
    rot,
    size,
    extrude,
    mat,
    col,
    font_path=None,
    align_x="CENTER",
    align_y="CENTER",
):
    """Create extruded 3D text with optional font file."""
    curve = bpy.data.curves.new(name=name, type="FONT")
    curve.body = body
    curve.size = size
    curve.extrude = extrude
    curve.bevel_depth = extrude * 0.08
    curve.align_x = align_x
    curve.align_y = align_y
    if font_path and os.path.exists(font_path):
        curve.font = bpy.data.fonts.load(font_path, check_existing=True)
    obj = bpy.data.objects.new(name, curve)
    obj.location = loc
    obj.rotation_euler = rot
    if mat is not None:
        obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj


def add_shelf_products(
    prefix,
    x_start,
    x_end,
    y_start,
    y_end,
    z_base,
    axis,
    mats,
    col,
    rng,
    style="cosmetics",
    facing=1,
):
    """Populate a shelf surface with neatly spaced bottles, jars, or lipstick trays."""
    prod_keys = (
        ["prod_berry", "prod_rose", "prod_nude", "prod_black", "prod_gold", "prod_cream"]
        if style == "cosmetics"
        else ["prod_sage", "prod_cream", "prod_amber", "prod_aqua", "prod_rose", "prod_gold"]
    )
    span = (y_end - y_start) if axis == "Y" else (x_end - x_start)
    count = max(4, int(span / 0.14))
    step = span / count

    for i in range(count):
        pos_along = (y_start if axis == "Y" else x_start) + (i + 0.5) * step
        depth_center = (x_start + x_end) * 0.5 if axis == "Y" else (y_start + y_end) * 0.5
        mat = mats[rng.choice(prod_keys)]
        cap_mat = mats["prod_gold"] if rng.random() < 0.45 else mats["prod_black"]

        px = depth_center if axis == "Y" else pos_along
        py = pos_along if axis == "Y" else depth_center

        # Place two staggered depth rows when shelf is deep enough
        kind = rng.choice(["bottle", "jar", "box", "tube"])
        if kind == "bottle":
            r = rng.uniform(0.022, 0.032)
            h = rng.uniform(0.11, 0.17)
            make_cylinder(f"{prefix}_Btl_{i}", r, h, (px, py, z_base + h * 0.5), mat, col, verts=16)
            make_cylinder(
                f"{prefix}_Cap_{i}",
                r * 0.58,
                0.03,
                (px, py, z_base + h + 0.015),
                cap_mat,
                col,
                verts=14,
            )
        elif kind == "jar":
            r = rng.uniform(0.032, 0.042)
            h = rng.uniform(0.055, 0.08)
            make_cylinder(f"{prefix}_Jar_{i}", r, h, (px, py, z_base + h * 0.5), mat, col, verts=18)
            make_cylinder(
                f"{prefix}_Lid_{i}",
                r * 0.98,
                0.018,
                (px, py, z_base + h + 0.009),
                cap_mat,
                col,
                verts=18,
            )
        elif kind == "box":
            w = rng.uniform(0.055, 0.075)
            d = rng.uniform(0.045, 0.065)
            h = rng.uniform(0.11, 0.16)
            sx, sy = (d, w) if axis == "Y" else (w, d)
            make_box(f"{prefix}_Box_{i}", (sx, sy, h), (px, py, z_base + h * 0.5), mat, col, bevel=0.003)
        else:
            # Trio of mini lipstick / gloss tubes
            for t in (-1, 0, 1):
                offset = t * 0.028
                tx = px + (0.0 if axis == "Y" else offset)
                ty = py + (offset if axis == "Y" else 0.0)
                make_cylinder(
                    f"{prefix}_Tube_{i}_{t}",
                    0.011,
                    0.075,
                    (tx, ty, z_base + 0.0375),
                    mats[rng.choice(prod_keys)],
                    col,
                    verts=12,
                )


# ---------------------------------------------------------------------------
# Store Sections
# ---------------------------------------------------------------------------

def build_architecture(mats):
    """Build floor, mall corridor apron, side walls, and back room doorway."""
    col = get_collection("01_Architecture")

    # Store interior oak plank floor (X: 0..7.30, Y: 0..6.00)
    make_box("Floor_Interior", (7.44, 6.14, 0.08), (3.65, 3.00, -0.04), mats["oak_floor"], col)

    # Exterior mall corridor apron in front of entrance (Y: -1.6..0.0)
    make_box("Floor_Mall_Tile", (7.76, 0.85, 0.078), (3.65, -0.45, -0.041), mats["mall_tile"], col)
    make_box("Floor_Mall_Marble", (7.76, 0.90, 0.078), (3.65, -1.30, -0.041), mats["mall_marble"], col)
    make_box("Cutaway_Plinth_Base", (7.86, 7.90, 0.08), (3.65, 2.20, -0.12), mats["charcoal"], col, bevel=0.01)

    # Left Wall (X = -0.07) & Oak Baseboard (cutaway height 2.92 m)
    make_box("Wall_Left", (0.14, 6.14, 2.92), (-0.07, 3.00, 1.46), mats["cream_wall"], col)
    make_box("Baseboard_Left", (0.02, 5.98, 0.10), (0.01, 3.00, 0.05), mats["oak_wood"], col)

    # Right Wall (X = 7.37) & Oak Baseboard
    make_box("Wall_Right", (0.14, 6.14, 2.92), (7.37, 3.00, 1.46), mats["cream_wall"], col)
    make_box("Baseboard_Right", (0.02, 5.98, 0.10), (7.29, 3.00, 0.05), mats["oak_wood"], col)

    # Back Wall split around Back Room Doorway (X = 3.20..4.20, Z = 0..2.22)
    make_box("Wall_Back_Left", (3.34, 0.14, 2.92), (1.53, 6.07, 1.46), mats["cream_wall"], col)
    make_box("Wall_Back_Right", (3.24, 0.14, 2.92), (5.82, 6.07, 1.46), mats["cream_wall"], col)
    make_box("Wall_Back_Header", (1.00, 0.14, 0.70), (3.70, 6.07, 2.57), mats["cream_wall"], col)

    # Oak architectural paneling flanking the back room doorway
    make_box("Back_Panel_Left", (0.48, 0.06, 2.86), (2.96, 5.97, 1.43), mats["oak_wood"], col, bevel=0.006)
    make_box("Back_Panel_Right", (0.48, 0.06, 2.86), (4.44, 5.97, 1.43), mats["oak_wood"], col, bevel=0.006)
    make_box("Back_Door_Header_Trim", (1.16, 0.16, 0.10), (3.70, 6.00, 2.27), mats["oak_wood"], col, bevel=0.005)
    make_box("Back_Door_Jamb_L", (0.08, 0.16, 2.22), (3.24, 6.00, 1.11), mats["oak_wood"], col)
    make_box("Back_Door_Jamb_R", (0.08, 0.16, 2.22), (4.16, 6.00, 1.11), mats["oak_wood"], col)

    # Recessed Back Room Door & Handle
    make_box("Back_Room_Door", (0.84, 0.05, 2.20), (3.70, 6.06, 1.10), mats["door_grey"], col, bevel=0.004)
    make_cylinder(
        "Back_Door_Handle", 0.012, 0.12, (4.02, 6.01, 1.02), mats["chrome"], col, rot=(0.0, math.pi / 2, 0.0)
    )

    # Front glass side storefront panels flanking the wide 4.0 m open doorway
    make_box("Glass_Front_Left", (0.72, 0.02, 2.52), (1.31, 0.0, 1.26), mats["glass"], col)
    make_box("Glass_Frame_Left", (0.74, 0.05, 0.04), (1.31, 0.0, 0.02), mats["alum"], col)
    make_box("Glass_Front_Right", (0.72, 0.02, 2.52), (5.99, 0.0, 1.26), mats["glass"], col)
    make_box("Glass_Frame_Right", (0.74, 0.05, 0.04), (5.99, 0.0, 0.02), mats["alum"], col)


def build_facade_and_signage(mats):
    """Build the burgundy entrance portal, warm LED neon trim, and 3D signage."""
    col = get_collection("02_Facade_Signage")

    # Burgundy portal pillars & top header fascia
    make_box("Facade_Pillar_L", (1.09, 0.34, 3.48), (0.405, -0.05, 1.74), mats["burgundy"], col, bevel=0.01)
    make_box("Facade_Pillar_R", (1.09, 0.34, 3.48), (6.895, -0.05, 1.74), mats["burgundy"], col, bevel=0.01)
    make_box("Facade_Header", (7.58, 0.34, 0.93), (3.65, -0.05, 3.015), mats["burgundy"], col, bevel=0.01)

    # Inner glowing LED neon frame inside portal opening (X = 0.95..6.35, Z = 0..2.55)
    make_box("Facade_LED_Left", (0.035, 0.04, 2.55), (0.965, -0.18, 1.275), mats["led_warm"], col)
    make_box("Facade_LED_Right", (0.035, 0.04, 2.55), (6.335, -0.18, 1.275), mats["led_warm"], col)
    make_box("Facade_LED_Top", (5.405, 0.04, 0.035), (3.65, -0.18, 2.535), mats["led_warm"], col)

    # Centered 3D Signage: BEAUTE & NURTURE + subtitle
    futura_font = "/System/Library/Fonts/Supplemental/Futura.ttc"
    make_text(
        "Sign_Beaute_Nurture",
        "BEAUTE & NURTURE",
        loc=(3.65, -0.225, 3.10),
        rot=(math.pi / 2, 0.0, 0.0),
        size=0.44,
        extrude=0.028,
        mat=mats["sign_gold"],
        col=col,
        font_path=futura_font,
    )
    make_text(
        "Sign_Subtitle",
        "COSMETICS   •   SKINCARE   •   WELLNESS",
        loc=(3.65, -0.222, 2.77),
        rot=(math.pi / 2, 0.0, 0.0),
        size=0.125,
        extrude=0.012,
        mat=mats["sign_gold"],
        col=col,
        font_path=futura_font,
    )


def build_wall_shelving_bay(
    prefix,
    wall_side,
    y_start,
    y_end,
    mats,
    col,
    rng,
    style="cosmetics",
    poster_offset=0,
):
    """Build one modular backlit retail shelving bay with base cabinet, 5 shelves, products, and top posters."""
    length = y_end - y_start
    y_mid = (y_start + y_end) * 0.5
    is_left = wall_side == "LEFT"
    x_wall = 0.0 if is_left else 7.30
    sign = 1.0 if is_left else -1.0

    # Lower oak cabinet base (Z = 0..0.48)
    make_box(
        f"{prefix}_BaseCab",
        (0.46, length, 0.48),
        (x_wall + sign * 0.23, y_mid, 0.24),
        mats["oak_wood"],
        col,
        bevel=0.005,
    )
    # Cabinet door seam reveals
    doors = 3
    door_w = length / doors
    for d in range(doors):
        dy = y_start + (d + 0.5) * door_w
        make_box(
            f"{prefix}_Door_{d}",
            (0.02, door_w - 0.02, 0.40),
            (x_wall + sign * 0.465, dy, 0.24),
            mats["oak_wood"],
            col,
            bevel=0.004,
        )

    # Backlit white display backplane (Z = 0.48..2.12)
    make_box(
        f"{prefix}_Backplane",
        (0.04, length - 0.04, 1.64),
        (x_wall + sign * 0.04, y_mid, 1.30),
        mats["backlit_white"],
        col,
    )
    # Side oak frame cheeks
    make_box(
        f"{prefix}_Side_A",
        (0.42, 0.04, 2.24),
        (x_wall + sign * 0.21, y_start + 0.02, 1.60),
        mats["oak_wood"],
        col,
        bevel=0.004,
    )
    make_box(
        f"{prefix}_Side_B",
        (0.42, 0.04, 2.24),
        (x_wall + sign * 0.21, y_end - 0.02, 1.60),
        mats["oak_wood"],
        col,
        bevel=0.004,
    )

    # 5 Product shelves (Z = 0.68, 0.98, 1.28, 1.58, 1.88)
    for idx, z in enumerate((0.68, 0.98, 1.28, 1.58, 1.88)):
        make_box(
            f"{prefix}_Shelf_{idx}",
            (0.36, length - 0.08, 0.026),
            (x_wall + sign * 0.24, y_mid, z),
            mats["offwhite_shelf"],
            col,
            bevel=0.003,
        )
        # Clear acrylic front shelf lip
        make_box(
            f"{prefix}_Lip_{idx}",
            (0.008, length - 0.08, 0.032),
            (x_wall + sign * 0.415, y_mid, z + 0.022),
            mats["glass"],
            col,
        )
        add_shelf_products(
            f"{prefix}_S{idx}",
            x_wall + sign * 0.14,
            x_wall + sign * 0.36,
            y_start + 0.08,
            y_end - 0.08,
            z + 0.013,
            "Y",
            mats,
            col,
            rng,
            style=style,
        )

    # Top cornice & 4 backlit editorial lightbox posters (Z = 2.15..2.68)
    make_box(
        f"{prefix}_Cornice",
        (0.46, length, 0.06),
        (x_wall + sign * 0.23, y_mid, 2.71),
        mats["oak_wood"],
        col,
        bevel=0.005,
    )
    make_box(
        f"{prefix}_HeaderShelf",
        (0.44, length, 0.04),
        (x_wall + sign * 0.22, y_mid, 2.14),
        mats["oak_wood"],
        col,
        bevel=0.004,
    )
    n_posters = 4
    pw = (length - 0.12) / n_posters
    for p in range(n_posters):
        py = y_start + 0.06 + (p + 0.5) * pw
        pmat = mats[f"poster_{((p + poster_offset) % 4) + 1}"]
        make_box(
            f"{prefix}_PosterFrame_{p}",
            (0.05, pw - 0.04, 0.50),
            (x_wall + sign * 0.36, py, 2.41),
            mats["charcoal"],
            col,
            bevel=0.004,
        )
        make_box(
            f"{prefix}_Poster_{p}",
            (0.02, pw - 0.08, 0.44),
            (x_wall + sign * 0.38, py, 2.41),
            pmat,
            col,
        )


def make_round_stool(name, loc, mats, col, height=0.45):
    """Build a minimalist oak-top round stool with 4 slender metal legs."""
    x, y, z0 = loc
    make_cylinder(f"{name}_Seat", 0.16, 0.036, (x, y, z0 + height), mats["oak_wood"], col, verts=28)
    for idx, ang in enumerate((0.4, 1.97, 3.54, 5.11)):
        lx = x + math.cos(ang) * 0.11
        ly = y + math.sin(ang) * 0.11
        make_cylinder(f"{name}_Leg_{idx}", 0.011, height - 0.02, (lx, ly, z0 + (height - 0.02) * 0.5), mats["alum"], col, verts=12)


def build_left_cosmetics_zone(mats, rng):
    """Build Left Wall cosmetics shelving, tester stools, and compact consultation nook."""
    col = get_collection("03_Left_Cosmetics")

    # Bay 1 & Bay 2 separated by vertical oak architectural pilaster
    build_wall_shelving_bay("LeftCosm_Bay1", "LEFT", 1.12, 3.30, mats, col, rng, style="cosmetics", poster_offset=0)
    make_box("LeftCosm_Pilaster", (0.48, 0.24, 2.75), (0.24, 3.44, 1.375), mats["oak_wood"], col, bevel=0.006)
    build_wall_shelving_bay("LeftCosm_Bay2", "LEFT", 3.58, 5.72, mats, col, rng, style="cosmetics", poster_offset=2)

    # Tester stools near cosmetics wall
    make_round_stool("Stool_Left_Front", (0.85, 1.85, 0.0), mats, col)
    make_round_stool("Stool_Left_Back", (0.85, 4.95, 0.0), mats, col)

    # Compact consultation desk with glass/acrylic divider (echoing Image 1)
    make_box("Consult_TableTop", (0.76, 0.58, 0.035), (1.58, 3.65, 0.74), mats["oak_wood"], col, bevel=0.005)
    for idx, (dx, dy) in enumerate(((-0.32, -0.24), (0.32, -0.24), (-0.32, 0.24), (0.32, 0.24))):
        make_cylinder(f"Consult_Leg_{idx}", 0.016, 0.72, (1.58 + dx, 3.65 + dy, 0.36), mats["oak_wood"], col, verts=14)
    make_box("Consult_Divider", (0.68, 0.014, 0.34), (1.58, 3.65, 0.93), mats["glass"], col)
    make_round_stool("Stool_Consult_A", (1.58, 3.12, 0.0), mats, col, height=0.45)
    make_round_stool("Stool_Consult_B", (1.58, 4.18, 0.0), mats, col, height=0.45)


def build_right_skincare_zone(mats, rng):
    """Build Right Wall skincare shelving bays."""
    col = get_collection("04_Right_Skincare")
    build_wall_shelving_bay("RightSkin_Bay1", "RIGHT", 1.55, 3.58, mats, col, rng, style="skincare", poster_offset=1)
    make_box("RightSkin_Pilaster", (0.48, 0.22, 2.75), (7.06, 3.71, 1.375), mats["oak_wood"], col, bevel=0.006)
    build_wall_shelving_bay("RightSkin_Bay2", "RIGHT", 3.84, 5.75, mats, col, rng, style="skincare", poster_offset=3)


def build_gondolas(mats, rng):
    """Build two central double-sided freestanding display gondolas + rotating hero display bottle."""
    col = get_collection("05_Center_Gondolas")
    futura_font = "/System/Library/Fonts/Supplemental/Futura.ttc"

    gondolas = [
        ("Gondola_1", 3.72, "SKINCARE"),
        ("Gondola_2", 5.20, "BEAUTE & NURTURE"),
    ]

    for g_name, gx, label_text in gondolas:
        y_start, y_end = 2.35, 4.55
        y_mid = (y_start + y_end) * 0.5
        length = y_end - y_start

        # Base oak plinth + central divider spine
        make_box(f"{g_name}_Plinth", (0.58, length, 0.20), (gx, y_mid, 0.10), mats["oak_wood"], col, bevel=0.006)
        make_box(f"{g_name}_Spine", (0.07, length - 0.04, 1.32), (gx, y_mid, 0.86), mats["oak_wood"], col, bevel=0.004)
        make_box(f"{g_name}_EndCap_F", (0.56, 0.04, 1.50), (gx, y_start + 0.02, 0.75), mats["oak_wood"], col, bevel=0.004)
        make_box(f"{g_name}_EndCap_B", (0.56, 0.04, 1.50), (gx, y_end - 0.02, 0.75), mats["oak_wood"], col, bevel=0.004)

        # Header sign box (Z = 1.44..1.70)
        make_box(f"{g_name}_Header", (0.14, length - 0.06, 0.24), (gx, y_mid, 1.58), mats["charcoal"], col, bevel=0.005)
        make_box(f"{g_name}_HeaderTrim", (0.16, length - 0.02, 0.03), (gx, y_mid, 1.71), mats["oak_wood"], col, bevel=0.003)

        # Bilingual/Category label on both left and right faces of header
        make_text(
            f"{g_name}_Sign_L",
            label_text,
            loc=(gx - 0.075, y_mid, 1.58),
            rot=(math.pi / 2, 0.0, -math.pi / 2),
            size=0.095,
            extrude=0.008,
            mat=mats["sign_gold"],
            col=col,
            font_path=futura_font,
        )
        make_text(
            f"{g_name}_Sign_R",
            label_text,
            loc=(gx + 0.075, y_mid, 1.58),
            rot=(math.pi / 2, 0.0, math.pi / 2),
            size=0.095,
            extrude=0.008,
            mat=mats["sign_gold"],
            col=col,
            font_path=futura_font,
        )

        # 4 shelves on each side (-X and +X)
        for idx, z in enumerate((0.36, 0.63, 0.90, 1.17)):
            for side_tag, sx_off in (("L", -0.16), ("R", 0.16)):
                make_box(
                    f"{g_name}_Shelf_{side_tag}_{idx}",
                    (0.24, length - 0.10, 0.022),
                    (gx + sx_off, y_mid, z),
                    mats["offwhite_shelf"],
                    col,
                    bevel=0.002,
                )
                make_box(
                    f"{g_name}_Lip_{side_tag}_{idx}",
                    (0.008, length - 0.10, 0.028),
                    (gx + sx_off * 1.72, y_mid, z + 0.018),
                    mats["glass"],
                    col,
                )
                add_shelf_products(
                    f"{g_name}_{side_tag}{idx}",
                    gx + sx_off - 0.06,
                    gx + sx_off + 0.06,
                    y_start + 0.10,
                    y_end - 0.10,
                    z + 0.011,
                    "Y",
                    mats,
                    col,
                    rng,
                    style="skincare",
                )

    # Hero rotating serum pedestal at front of Gondola 1 (animated showcase detail!)
    ped_x, ped_y = 3.72, 2.02
    make_cylinder("Hero_Pedestal", 0.17, 0.88, (ped_x, ped_y, 0.44), mats["oak_wood"], col, verts=32)
    make_cylinder("Hero_Pedestal_Top", 0.18, 0.025, (ped_x, ped_y, 0.89), mats["sign_gold"], col, verts=32)

    hero_pivot = make_empty("Hero_Serum_Pivot", (ped_x, ped_y, 0.91), col)

    bottle = make_cylinder("Hero_Serum_Bottle", 0.055, 0.16, (ped_x, ped_y, 0.99), mats["prod_amber"], col, verts=28)
    cap = make_cylinder("Hero_Serum_Cap", 0.032, 0.05, (ped_x, ped_y, 1.095), mats["prod_gold"], col, verts=24)
    dropper = make_cylinder("Hero_Serum_Dropper", 0.012, 0.035, (ped_x, ped_y, 1.135), mats["prod_gold"], col, verts=16)
    for part in (bottle, cap, dropper):
        parent_keep_world(part, hero_pivot)

    return hero_pivot


def build_vanity_and_scale(mats):
    """Build the curved oak Makeup Vanity, glowing oval LED Mirror, Swivel Stool, and Health Scale."""
    col = get_collection("06_Vanity_Scale")

    vx, vy = 2.28, 1.68
    vanity_root = make_empty("Vanity_Ensemble_Root", (vx, vy, 0.0), col)

    # Sculptural curved oak vanity table
    v_parts = [
        make_box("Vanity_Top", (1.30, 0.50, 0.045), (vx, vy, 0.78), mats["oak_wood"], col, bevel=0.012),
        make_box("Vanity_Apron", (1.20, 0.44, 0.09), (vx, vy, 0.715), mats["oak_wood"], col, bevel=0.006),
    ]

    # Solid continuous oak side pedestals (Left & Right, Z = 0..0.76)
    for side, sx in (("L", vx - 0.54), ("R", vx + 0.54)):
        v_parts.append(make_box(f"Vanity_Leg_{side}_Col", (0.10, 0.40, 0.74), (sx, vy, 0.37), mats["oak_wood"], col, bevel=0.022))
        v_parts.append(make_box(f"Vanity_Leg_{side}_Foot", (0.13, 0.48, 0.07), (sx, vy, 0.035), mats["oak_wood"], col, bevel=0.015))

    # Oval/Arch Illuminated Mirror on +Y side facing -Y (toward stool & entrance)
    mx, my, mz = vx, vy + 0.17, 1.28
    backing = make_cylinder(
        "Vanity_Mirror_Backing", 0.44, 0.036, (mx, my + 0.018, mz), mats["oak_wood"], col, rot=(math.pi / 2, 0.0, 0.0), verts=48
    )
    backing.scale = (1.06, 1.14, 1.0)

    halo = make_cylinder(
        "Vanity_Mirror_LED_Halo", 0.43, 0.024, (mx, my - 0.002, mz), mats["led_warm"], col, rot=(math.pi / 2, 0.0, 0.0), verts=48
    )
    halo.scale = (1.03, 1.11, 1.0)

    glass_mirror = make_cylinder(
        "Vanity_Mirror_Glass", 0.405, 0.018, (mx, my - 0.010, mz), mats["mirror"], col, rot=(math.pi / 2, 0.0, 0.0), verts=48
    )
    glass_mirror.scale = (1.02, 1.10, 1.0)

    # Tabletop vanity props
    v_parts.extend([
        backing,
        halo,
        glass_mirror,
        make_cylinder("Vanity_Cup", 0.038, 0.10, (vx + 0.40, vy - 0.05, 0.85), mats["prod_cream"], col, verts=20),
        make_cylinder("Vanity_Serum", 0.026, 0.11, (vx - 0.40, vy - 0.06, 0.855), mats["prod_amber"], col, verts=18),
        make_cylinder("Vanity_Compact", 0.048, 0.022, (vx - 0.25, vy - 0.08, 0.81), mats["prod_rose"], col, verts=20),
    ])

    # Swivel Vanity Stool on -Y side (rigged around pivot for subtle animation)
    sx, sy = vx, vy - 0.50
    v_parts.append(make_cylinder("VanityStool_Base", 0.19, 0.02, (sx, sy, 0.01), mats["chrome"], col, verts=32))
    v_parts.append(make_cylinder("VanityStool_Stem", 0.024, 0.42, (sx, sy, 0.22), mats["chrome"], col, verts=20))

    stool_pivot = make_empty("VanityStool_Pivot", (sx, sy, 0.44), col)
    seat = make_cylinder("VanityStool_Seat", 0.18, 0.065, (sx, sy, 0.46), mats["white_seat"], col, verts=28)
    back = make_box("VanityStool_Back", (0.28, 0.05, 0.18), (sx, sy - 0.15, 0.57), mats["white_seat"], col, bevel=0.02)
    for part in (seat, back):
        parent_keep_world(part, stool_pivot)
    v_parts.append(stool_pivot)

    # Cylindrical waste bin beside vanity
    v_parts.append(make_cylinder("Vanity_WasteBin", 0.095, 0.28, (vx - 0.74, vy - 0.18, 0.14), mats["alum"], col, verts=24))

    for vp in v_parts:
        parent_keep_world(vp, vanity_root)
    # Angle vanity toward the center-right entrance & aisle
    vanity_root.rotation_euler = (0.0, 0.0, math.radians(-52.0))

    # Freestanding Digital Body Composition / Health Scale (X = 1.42, Y = 1.35, facing entrance)
    hx, hy = 1.42, 1.30
    make_box("HealthScale_Platform", (0.42, 0.42, 0.055), (hx, hy, 0.0275), mats["charcoal"], col, bevel=0.01)
    for px, py in ((-0.11, -0.11), (0.11, -0.11), (-0.11, 0.11), (0.11, 0.11)):
        make_box(f"HealthScale_Pad_{px:.2f}_{py:.2f}", (0.14, 0.14, 0.01), (hx + px, hy + py, 0.058), mats["alum"], col, bevel=0.002)
    make_box("HealthScale_Column", (0.055, 0.055, 1.02), (hx, hy + 0.16, 0.56), mats["charcoal"], col, bevel=0.006)
    make_box(
        "HealthScale_Head",
        (0.24, 0.05, 0.17),
        (hx, hy + 0.14, 1.08),
        mats["charcoal"],
        col,
        rot=(-0.45, 0.0, 0.0),
        bevel=0.008,
    )
    make_box(
        "HealthScale_Screen",
        (0.20, 0.01, 0.13),
        (hx, hy + 0.115, 1.09),
        mats["screen_ui"],
        col,
        rot=(-0.45, 0.0, 0.0),
    )

    # Tester pouch / bag beside scale
    make_box("Tester_Bag", (0.22, 0.12, 0.28), (1.76, 1.04, 0.14), mats["charcoal"], col, bevel=0.03)

    return stool_pivot


def build_promo_displays(mats, rng):
    """Build front entrance promotional A-frame easel, wooden basket plinth, accessory stand, and slim scale."""
    col = get_collection("07_Promo_Display")

    # Left Entrance A-Frame Easel Sign (X = 1.25, Y = 0.58)
    ex, ey = 1.25, 0.58
    erot = (0.0, 0.0, -0.45)
    easel_root = make_empty("Promo_Easel_Root", (ex, ey, 0.0), col)

    parts = [
        make_box("Easel_Leg_L", (0.03, 0.03, 1.05), (ex - 0.22, ey, 0.51), mats["oak_wood"], col, rot=(0.18, 0.0, 0.0)),
        make_box("Easel_Leg_R", (0.03, 0.03, 1.05), (ex + 0.22, ey, 0.51), mats["oak_wood"], col, rot=(0.18, 0.0, 0.0)),
        make_box("Easel_Leg_Back", (0.03, 0.03, 1.00), (ex, ey + 0.24, 0.48), mats["oak_wood"], col, rot=(-0.26, 0.0, 0.0)),
        make_box("Easel_Board", (0.50, 0.025, 0.66), (ex, ey - 0.03, 0.64), mats["promo_board"], col, rot=(0.18, 0.0, 0.0), bevel=0.005),
        make_box("Easel_Banner", (0.44, 0.01, 0.14), (ex, ey - 0.078, 0.84), mats["promo_accent"], col, rot=(0.18, 0.0, 0.0)),
        make_box("Easel_GraphicBar", (0.34, 0.01, 0.18), (ex, ey - 0.04, 0.62), mats["poster_1"], col, rot=(0.18, 0.0, 0.0)),
    ]
    for p in parts:
        parent_keep_world(p, easel_root)
    easel_root.rotation_euler = erot

    # Right Entrance Promotional Plinth + 3 Wicker/Wood Baskets + Lollipop Price Tags
    px, py = 6.22, 0.62
    make_box("Promo_Plinth", (1.12, 0.50, 0.34), (px, py, 0.17), mats["oak_wood"], col, bevel=0.006)
    for idx, bx in enumerate((px - 0.34, px, px + 0.34)):
        make_box(f"Promo_Basket_{idx}", (0.28, 0.36, 0.18), (bx, py, 0.43), mats["wicker"], col, bevel=0.008)
        # Fill basket with colorful mini items
        for m in range(5):
            mx = bx + rng.uniform(-0.08, 0.08)
            my = py + rng.uniform(-0.10, 0.10)
            make_cylinder(
                f"Promo_Mini_{idx}_{m}",
                0.026,
                0.08,
                (mx, my, 0.52),
                mats[rng.choice(["prod_rose", "prod_sage", "prod_cream", "prod_berry"])],
                col,
                rot=(rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), 0.0),
                verts=12,
            )
        # Lollipop price topper tag
        make_cylinder(f"Promo_TagStem_{idx}", 0.005, 0.24, (bx, py + 0.10, 0.60), mats["alum"], col, verts=8)
        make_cylinder(
            f"Promo_TagDisc_{idx}",
            0.065,
            0.012,
            (bx, py + 0.10, 0.74),
            mats["promo_board"],
            col,
            rot=(math.pi / 2, 0.0, 0.0),
            verts=20,
        )

    # Stack of shopping baskets next to plinth (X = 5.42, Y = 0.62)
    for b in range(4):
        make_box(f"Shopping_Basket_{b}", (0.26, 0.34, 0.14), (5.42, 0.62, 0.07 + b * 0.065), mats["wicker"], col, bevel=0.006)

    # Right-Front Hanging Accessory Display Stand (X = 6.38, Y = 1.25)
    ax, ay = 6.38, 1.25
    make_box("AccStand_Base", (0.48, 0.32, 0.06), (ax, ay, 0.03), mats["oak_wood"], col, bevel=0.005)
    make_box("AccStand_Panel", (0.44, 0.04, 1.28), (ax, ay, 0.68), mats["charcoal"], col, bevel=0.004)
    for row_z in (0.45, 0.75, 1.05):
        for col_x in (-0.14, 0.0, 0.14):
            make_box(
                f"AccPouch_{row_z:.2f}_{col_x:.2f}",
                (0.10, 0.025, 0.15),
                (ax + col_x, ay - 0.035, row_z),
                mats[rng.choice(["prod_rose", "prod_aqua", "prod_sage", "prod_cream"])],
                col,
                bevel=0.003,
            )

    # Secondary slim upright scale near right entrance (matching Image 2)
    sx, sy = 5.95, 1.32
    make_box("SlimScale_Base", (0.30, 0.32, 0.04), (sx, sy, 0.02), mats["offwhite_shelf"], col, bevel=0.006)
    make_box("SlimScale_Post", (0.04, 0.04, 0.96), (sx, sy + 0.12, 0.50), mats["alum"], col, bevel=0.004)
    make_box("SlimScale_Head", (0.18, 0.04, 0.13), (sx, sy + 0.10, 1.00), mats["charcoal"], col, rot=(0.4, 0.0, 0.0), bevel=0.005)


def build_ceiling_hvac(mats):
    """Build suspended cutaway AC duct trunk, louvered vents, and track lighting rails + heads."""
    col = get_collection("08_Ceiling_HVAC")

    # Central frosted glass/acrylic HVAC duct trunk (X = 3.35..3.95, Y = 0.25..5.75, Z = 2.95)
    make_box("AC_Duct_Glass", (0.58, 5.50, 0.10), (3.65, 3.00, 2.96), mats["frosted_glass"], col)
    make_box("AC_Duct_Rail_L", (0.03, 5.52, 0.12), (3.35, 3.00, 2.96), mats["alum"], col)
    make_box("AC_Duct_Rail_R", (0.03, 5.52, 0.12), (3.95, 3.00, 2.96), mats["alum"], col)

    # Two square louvered AC vents along the duct
    for idx, vy in enumerate((1.75, 4.35)):
        make_box(f"AC_Vent_Frame_{idx}", (0.52, 0.52, 0.04), (3.65, vy, 2.90), mats["offwhite_shelf"], col, bevel=0.004)
        for louver in (-0.15, -0.05, 0.05, 0.15):
            make_box(f"AC_Vent_Slit_{idx}_{louver:.2f}", (0.40, 0.02, 0.02), (3.65, vy + louver, 2.89), mats["charcoal"], col)

    # Track lighting rails + cylindrical spotlights
    tracks = [
        ("Track_Left", (1.18, 3.35, 2.96), (0.035, 4.60, 0.035), "Y", 1.18, (1.5, 2.2, 3.0, 3.8, 4.6, 5.3), (0.0, 0.48, 0.0)),
        ("Track_Right", (6.12, 3.55, 2.96), (0.035, 4.30, 0.035), "Y", 6.12, (1.8, 2.6, 3.4, 4.2, 5.0), (0.0, -0.48, 0.0)),
        ("Track_Back", (3.65, 5.15, 2.96), (4.40, 0.035, 0.035), "X", 5.15, (2.0, 3.0, 4.3, 5.3), (-0.42, 0.0, 0.0)),
    ]

    for tname, tloc, tsize, axis, fixed_coord, positions, head_rot in tracks:
        make_box(f"{tname}_Rail", tsize, tloc, mats["alum"], col)
        for idx, p in enumerate(positions):
            hx = fixed_coord if axis == "Y" else p
            hy = p if axis == "Y" else fixed_coord
            make_cylinder(f"{tname}_Stem_{idx}", 0.01, 0.07, (hx, hy, 2.91), mats["alum"], col, verts=10)
            make_cylinder(f"{tname}_Can_{idx}", 0.038, 0.11, (hx, hy, 2.84), mats["offwhite_shelf"], col, rot=head_rot, verts=18)
            make_cylinder(f"{tname}_Lens_{idx}", 0.032, 0.01, (hx, hy, 2.79), mats["led_warm"], col, rot=head_rot, verts=16)


# ---------------------------------------------------------------------------
# Lighting, Cameras & Animation
# ---------------------------------------------------------------------------

def add_area_light(name, loc, rot, energy, size_x, size_y, color, col):
    """Create an EEVEE soft area light."""
    ldata = bpy.data.lights.new(name=name, type="AREA")
    ldata.energy = energy
    ldata.shape = "RECTANGLE"
    ldata.size = size_x
    ldata.size_y = size_y
    ldata.color = color
    lobj = bpy.data.objects.new(name=name, object_data=ldata)
    lobj.location = loc
    lobj.rotation_euler = rot
    link_obj(lobj, col)
    return lobj


def add_spot_light(name, loc, target_loc, energy, spot_deg, color, col):
    """Create an aimed track spotlight."""
    ldata = bpy.data.lights.new(name=name, type="SPOT")
    ldata.energy = energy
    ldata.spot_size = math.radians(spot_deg)
    ldata.spot_blend = 0.60
    ldata.shadow_soft_size = 0.12
    ldata.color = color
    lobj = bpy.data.objects.new(name=name, object_data=ldata)
    lobj.location = loc
    direction = Vector(target_loc) - Vector(loc)
    lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    link_obj(lobj, col)
    return lobj


def add_camera(name, loc, target_obj, col, lens=32.0):
    """Create a camera with a Track To constraint pointing at `target_obj`."""
    cdata = bpy.data.cameras.new(name=name)
    cdata.lens = lens
    cdata.clip_end = 150.0
    cobj = bpy.data.objects.new(name=name, object_data=cdata)
    cobj.location = loc
    con = cobj.constraints.new(type="TRACK_TO")
    con.target = target_obj
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"
    link_obj(cobj, col)
    return cobj


def setup_lighting_and_animation(mats, hero_pivot, stool_pivot):
    """Configure world lighting, interior lights, cameras, and 180-frame tour animation."""
    col = get_collection("09_Lighting_Camera")
    scene = bpy.context.scene

    # Architectural warm-neutral studio world
    world = scene.world or bpy.data.worlds.new("World")
    scene.world = world
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.82, 0.79, 0.75, 1.0)
        bg.inputs["Strength"].default_value = 0.55

    # Soft global key/fill lights
    sun_data = bpy.data.lights.new(name="Sun_Arch_Key", type="SUN")
    sun_data.energy = 1.8
    sun_data.angle = math.radians(12.0)
    sun_data.color = (1.0, 0.97, 0.92)
    sun = bpy.data.objects.new("Sun_Arch_Key", sun_data)
    sun.rotation_euler = (math.radians(48), math.radians(18), math.radians(-35))
    link_obj(sun, col)

    # Warm retail overhead area lights (under track lines & center)
    interior_lights = [
        add_area_light("Area_Center_Warm", (3.65, 3.00, 2.82), (0.0, 0.0, 0.0), 140.0, 2.2, 4.0, (1.0, 0.94, 0.85), col),
        add_area_light("Area_Left_Wash", (1.45, 3.30, 2.75), (0.0, -0.35, 0.0), 85.0, 1.0, 3.6, (1.0, 0.95, 0.88), col),
        add_area_light("Area_Right_Wash", (5.85, 3.40, 2.75), (0.0, 0.35, 0.0), 85.0, 1.0, 3.6, (1.0, 0.95, 0.88), col),
        add_area_light("Area_Facade_Fill", (3.65, -2.60, 2.50), (math.radians(65), 0.0, 0.0), 48.0, 4.5, 1.6, (1.0, 0.96, 0.90), col),
    ]

    # Track spotlights highlighting focal zones
    spots = [
        add_spot_light("Spot_Cosmetics_1", (1.20, 2.20, 2.80), (0.30, 2.20, 1.25), 95.0, 58.0, (1.0, 0.93, 0.82), col),
        add_spot_light("Spot_Cosmetics_2", (1.20, 4.60, 2.80), (0.30, 4.60, 1.25), 95.0, 58.0, (1.0, 0.93, 0.82), col),
        add_spot_light("Spot_Skincare_1", (6.10, 2.50, 2.80), (6.95, 2.50, 1.25), 95.0, 58.0, (1.0, 0.93, 0.82), col),
        add_spot_light("Spot_Skincare_2", (6.10, 4.70, 2.80), (6.95, 4.70, 1.25), 95.0, 58.0, (1.0, 0.93, 0.82), col),
        add_spot_light("Spot_Vanity", (2.42, 2.35, 2.80), (2.28, 1.68, 0.95), 115.0, 54.0, (1.0, 0.94, 0.84), col),
        add_spot_light("Spot_Gondolas", (4.45, 3.45, 2.80), (4.45, 3.45, 0.90), 120.0, 68.0, (1.0, 0.95, 0.86), col),
        add_spot_light("Spot_Promo_Right", (5.95, 1.50, 2.75), (6.20, 0.65, 0.45), 85.0, 55.0, (1.0, 0.94, 0.84), col),
    ]

    # Target Empty for cameras
    cam_target = make_empty("Target_StoreCenter", (3.65, 2.90, 1.15), col)

    # Main Tour Camera + Static Reference Cameras
    cam_tour = add_camera("Cam_Tour", (-1.8, -6.4, 6.8), cam_target, col, lens=30.0)
    add_camera("Cam_Iso_FrontLeft", (-1.8, -6.4, 6.8), cam_target, col, lens=30.0)
    add_camera("Cam_Iso_FrontRight", (9.2, -6.2, 6.8), cam_target, col, lens=30.0)
    add_camera("Cam_Entrance_Interior", (3.65, -5.60, 2.25), cam_target, col, lens=28.0)
    scene.camera = cam_tour

    # --- Keyframe Animation (Frames 1..180 @ 30fps = 6.0s) ---
    scene.frame_start = 1
    scene.frame_end = 180
    scene.render.fps = 30

    # 1) Smooth 4-point architectural camera flythrough (clear cutaway views throughout)
    cam_keyframes = [
        (1, (-1.80, -6.40, 6.80), (3.65, 2.80, 1.15)),
        (55, (3.65, -5.60, 2.25), (3.65, 2.95, 1.35)),
        (115, (9.20, -6.20, 6.80), (3.65, 2.85, 1.15)),
        (180, (3.65, -4.80, 8.40), (3.65, 2.95, 1.05)),
    ]
    for frame, cloc, tloc in cam_keyframes:
        cam_tour.location = cloc
        cam_tour.keyframe_insert(data_path="location", frame=frame)
        cam_target.location = tloc
        cam_target.keyframe_insert(data_path="location", frame=frame)

    # 2) Subtle store lighting warm-up (frames 1..25)
    led_bsdf = mats["led_warm"].node_tree.nodes.get("Principled BSDF")
    led_inp = led_bsdf.inputs["Emission Strength"]
    led_inp.default_value = 2.0
    led_inp.keyframe_insert(data_path="default_value", frame=1)
    led_inp.default_value = 9.0
    led_inp.keyframe_insert(data_path="default_value", frame=25)

    for lobj in interior_lights + spots:
        full_energy = lobj.data.energy
        lobj.data.energy = full_energy * 0.35
        lobj.data.keyframe_insert(data_path="energy", frame=1)
        lobj.data.energy = full_energy
        lobj.data.keyframe_insert(data_path="energy", frame=25)

    # 3) Hero serum bottle continuous 360-degree showcase rotation
    hero_pivot.rotation_euler = (0.0, 0.0, 0.0)
    hero_pivot.keyframe_insert(data_path="rotation_euler", index=2, frame=1)
    hero_pivot.rotation_euler = (0.0, 0.0, math.tau)
    hero_pivot.keyframe_insert(data_path="rotation_euler", index=2, frame=180)
    ad = hero_pivot.animation_data
    if ad and ad.action:
        for layer in ad.action.layers:
            for strip in layer.strips:
                cbag = strip.channelbag(ad.action_slot)
                if cbag:
                    for fc in cbag.fcurves:
                        for kp in fc.keyframe_points:
                            kp.interpolation = "LINEAR"

    # 4) Vanity swivel stool gentle idle turn
    for frame, deg in ((1, -10.0), (90, 12.0), (180, -10.0)):
        stool_pivot.rotation_euler = (0.0, 0.0, math.radians(deg))
        stool_pivot.keyframe_insert(data_path="rotation_euler", index=2, frame=frame)

    # EEVEE & Render Defaults
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 24
    scene.eevee.use_raytracing = True
    scene.eevee.use_shadows = True
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"


def main():
    clear_scene()
    rng = random.Random(42)
    mats = build_materials()

    build_architecture(mats)
    build_facade_and_signage(mats)
    build_left_cosmetics_zone(mats, rng)
    build_right_skincare_zone(mats, rng)
    hero_pivot = build_gondolas(mats, rng)
    stool_pivot = build_vanity_and_scale(mats)
    build_promo_displays(mats, rng)
    build_ceiling_hvac(mats)
    setup_lighting_and_animation(mats, hero_pivot, stool_pivot)

    os.makedirs(RENDERS_DIR, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print(f"Saved Blender store scene to: {BLEND_PATH}")


if __name__ == "__main__":
    main()
