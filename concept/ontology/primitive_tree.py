"""Foundational verifiable primitive ontology (configurable 32 or 64 primitives)."""

from concept.ontology.addressing import SemanticAddressTree
from concept.ontology.schema import Primitive, SemanticClass


FOUNDATIONAL_PRIMITIVES: tuple[Primitive, ...] = (
    # 1. Geometric (1.*)
    Primitive("prim:geometric", "geometric", "1", SemanticClass.GEOMETRIC, "Spatial shape and metric properties."),
    Primitive("prim:shape", "shape", "1.1", SemanticClass.GEOMETRIC, "Boundary form of an object."),
    Primitive("prim:sphere", "sphere", "1.1.1", SemanticClass.GEOMETRIC, "3D locus equidistant from center."),
    Primitive("prim:cube", "cube", "1.1.2", SemanticClass.GEOMETRIC, "Regular 6-faced hexahedron."),
    Primitive("prim:cylinder", "cylinder", "1.1.3", SemanticClass.GEOMETRIC, "Extruded circular cross-section."),
    Primitive("prim:planar", "planar", "1.1.4", SemanticClass.GEOMETRIC, "Flat 2D surface geometry."),
    Primitive("prim:curved", "curved", "1.1.5", SemanticClass.GEOMETRIC, "Non-zero surface curvature."),
    Primitive("prim:symmetric", "symmetric", "1.1.6", SemanticClass.GEOMETRIC, "Invariant under spatial symmetry."),
    Primitive("prim:hollow", "hollow", "1.2", SemanticClass.GEOMETRIC, "Contains an interior void."),
    Primitive("prim:solid_filled", "solid_filled", "1.2.1", SemanticClass.GEOMETRIC, "Uniformly filled interior."),
    # 2. Topological & Spatial (2.*)
    Primitive("prim:spatial", "spatial", "2", SemanticClass.SPATIAL, "Position, containment, and connectivity."),
    Primitive("prim:connected", "connected", "2.1", SemanticClass.TOPOLOGICAL, "Single connected component."),
    Primitive("prim:cyclic", "cyclic", "2.1.1", SemanticClass.TOPOLOGICAL, "Contains a closed path / cycle."),
    Primitive("prim:acyclic", "acyclic", "2.1.2", SemanticClass.TOPOLOGICAL, "Contains no cycles."),
    Primitive("prim:container", "container", "2.2", SemanticClass.TOPOLOGICAL, "Capable of enclosing another entity."),
    Primitive("prim:inside", "inside", "2.2.1", SemanticClass.SPATIAL, "Located within a bounding region."),
    Primitive("prim:adjacent", "adjacent", "2.2.2", SemanticClass.SPATIAL, "In direct boundary contact."),
    Primitive("prim:open_boundary", "open_boundary", "2.2.3", SemanticClass.TOPOLOGICAL, "Has an aperture allowing entry."),
    Primitive("prim:closed_boundary", "closed_boundary", "2.2.4", SemanticClass.TOPOLOGICAL, "Completely sealed boundary."),
    # 3. Material (3.*)
    Primitive("prim:material", "material", "3", SemanticClass.MATERIAL, "Constituent matter and mechanical response."),
    Primitive("prim:elastic", "elastic", "3.1", SemanticClass.MATERIAL, "Stores elastic energy and recovers shape after deformation."),
    Primitive("prim:rigid", "rigid", "3.2", SemanticClass.MATERIAL, "Resists deformation under load."),
    Primitive("prim:brittle", "brittle", "3.3", SemanticClass.MATERIAL, "Fractures before significant plastic deformation."),
    Primitive("prim:rubber", "rubber", "3.1.1", SemanticClass.MATERIAL, "Elastomeric polymer material."),
    Primitive("prim:metal", "metal", "3.2.1", SemanticClass.MATERIAL, "Conductive crystalline metallic solid."),
    Primitive("prim:glass", "glass", "3.3.1", SemanticClass.MATERIAL, "Amorphous brittle silicate solid."),
    Primitive("prim:wood", "wood", "3.2.2", SemanticClass.MATERIAL, "Fibrous organic structural solid."),
    Primitive("prim:inflated", "inflated", "3.4", SemanticClass.MATERIAL, "Pressurized with internal gas."),
    Primitive("prim:transparent", "transparent", "3.5", SemanticClass.MATERIAL, "Transmits visible light."),
    Primitive("prim:opaque", "opaque", "3.6", SemanticClass.MATERIAL, "Blocks transmission of visible light."),
    # 4. Quantitative & Color/Scale (4.*)
    Primitive("prim:quantitative", "quantitative", "4", SemanticClass.QUANTITATIVE, "Measurable scalar and comparative traits."),
    Primitive("prim:small", "small", "4.1", SemanticClass.QUANTITATIVE, "Compact spatial extent (<10cm scale)."),
    Primitive("prim:medium_size", "medium_size", "4.2", SemanticClass.QUANTITATIVE, "Hand/tabletop spatial extent."),
    Primitive("prim:large", "large", "4.3", SemanticClass.QUANTITATIVE, "Large spatial extent (>1m scale)."),
    Primitive("prim:heavy", "heavy", "4.4", SemanticClass.QUANTITATIVE, "High mass relative to volume."),
    Primitive("prim:lightweight", "lightweight", "4.5", SemanticClass.QUANTITATIVE, "Low mass relative to size."),
    Primitive("prim:red", "red", "4.6.1", SemanticClass.ENTITY, "Red spectral reflectance."),
    Primitive("prim:blue", "blue", "4.6.2", SemanticClass.ENTITY, "Blue spectral reflectance."),
    Primitive("prim:orange", "orange", "4.6.3", SemanticClass.ENTITY, "Orange spectral reflectance."),
    # 5. Dynamic & Functional (5.*)
    Primitive("prim:dynamic", "dynamic", "5", SemanticClass.DYNAMIC, "Motion, forces, and physical state transitions."),
    Primitive("prim:rollable", "rollable", "5.1", SemanticClass.DYNAMIC, "Capable of rolling smoothly on a flat plane."),
    Primitive("prim:rebound_capable", "rebound_capable", "5.2", SemanticClass.DYNAMIC, "Rebounds noticeably upon collision."),
    Primitive("prim:stackable", "stackable", "5.3", SemanticClass.DYNAMIC, "Rests stably when stacked vertically."),
    Primitive("prim:fragile_impact", "fragile_impact", "5.4", SemanticClass.DYNAMIC, "Prone to fracture under collision."),
    Primitive("prim:buoyant", "buoyant", "5.5", SemanticClass.DYNAMIC, "Floats in standard liquid water."),
    Primitive("prim:sport_equipment", "sport_equipment", "5.6", SemanticClass.ENTITY, "Used in structured athletic play."),
    Primitive("prim:collision", "collision", "5.7", SemanticClass.DYNAMIC, "Impact event between two bodies."),
    # 6. Logical (6.*)
    Primitive("prim:logical", "logical", "6", SemanticClass.LOGICAL, "Formal truth, inference, and set relations."),
    Primitive("prim:and", "and", "6.1", SemanticClass.LOGICAL, "Logical conjunction."),
    Primitive("prim:or", "or", "6.2", SemanticClass.LOGICAL, "Logical disjunction."),
    Primitive("prim:not", "not", "6.3", SemanticClass.LOGICAL, "Logical negation."),
    Primitive("prim:implies", "implies", "6.4", SemanticClass.LOGICAL, "Material implication."),
    Primitive("prim:contradicts", "contradicts", "6.5", SemanticClass.LOGICAL, "Mutually inconsistent propositions."),
    Primitive("prim:transitive", "transitive", "6.6", SemanticClass.LOGICAL, "Relation closed under composition."),
)


def build_primitive_tree(tier: int = 64) -> SemanticAddressTree:
    if tier not in (32, 64):
        raise ValueError("Genesis initial ontology supports tier 32 or 64")
    tree = SemanticAddressTree()
    for prim in FOUNDATIONAL_PRIMITIVES[:tier]:
        tree.register(prim)
    return tree
