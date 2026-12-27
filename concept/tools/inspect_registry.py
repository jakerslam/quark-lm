"""CLI inspector for Quark Concept ontology, set refinement, and selective expansion."""

import argparse

from concept.ontology.registry import build_genesis_registry
from concept.operators.sets import ConceptualSetEngine
from concept.representations.resolution import ResolutionLevel, SemanticResolver


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--intersect", nargs="*", default=None, help="primitive IDs to intersect (e.g. prim:orange prim:sphere)")
    parser.add_argument("--concept", type=str, default="concept:basketball")
    parser.add_argument("--query", type=str, default="Why does it bounce?")
    args = parser.parse_args()

    reg = build_genesis_registry()
    sets = ConceptualSetEngine(reg)
    resolver = SemanticResolver(reg)

    print(f"Foundational primitives: {len(reg.primitives.all_primitives())} | Curated concepts: {len(reg.concepts)}")
    if args.intersect:
        matches = sorted(sets.intersection(*args.intersect))
        print(f"Intersection {args.intersect} -> {matches}")

    for lvl in (ResolutionLevel.IDENTITY, ResolutionLevel.MINIMAL, ResolutionLevel.ACTIVE, ResolutionLevel.EXPANDED):
        desc = resolver.resolve(
            args.concept,
            level=lvl,
            query=args.query,
            context_primitives={"prim:collision"},
        )
        print(f"[{lvl.value:<8}] active={len(desc.active_primitives):>2} prims={desc.active_primitives[:6]} facts={[f.conclusion for f in desc.derived_facts]}")


if __name__ == "__main__":
    main()
