"""Post-lock structural deduplication ablation for the wide neighborhood."""

from siege import Catalog, Investigation, library, load, play, stream


def main():
    model = load()
    for family in ("electric", "flow"):
        original = library(family, 1000, "wide", len(model.records))
        unique = list(dict.fromkeys(original))
        queries = list(stream(family, 11))
        arms = [Investigation(Catalog(model, rows, "composite")) for rows in (original, unique)]
        a, b = [play(arm, queries)[0] for arm in arms]
        assert a == b
        print(family, "rows", len(original), len(unique), "calls",
              arms[0].cost["executed"], arms[1].cost["executed"])


if __name__ == "__main__":
    main()
