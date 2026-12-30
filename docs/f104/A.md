# 104A · Addresses, placement and permanence

**Keep stable logical IDs. Treat coordinates as an optional view.** We found no reason to require a permanent multidimensional address for every executable concept.

## Definition

A point has a persistent identity u and one executable definition. A primitive denotes an elementary transition. A composite denotes an ordered sequence of other points, preserving repeated operands. In the Cycle 100 panel each nonleaf has exactly two ordered children. A position c(u) names an occupied site. An outgoing record at u can store just c(v)−c(u) and a port. Resolving adds the displacement and checks occupancy. There is no automatic reverse list. In a fixed frame this is a bijective coding of destinations given the source. Conditional entropy is unchanged. Costs can change through locality, physical packing, decoding and reuse of common patterns.

In growth.py addresses have a region and a local tuple. Axis and digit coordinates are integers. Canonicalize away trailing zero digits after the first two in the expanding case. For a cross-region edge send the destination region plus coordinate differences after zero padding. No old local coordinate needs rewriting as more significant base-eight digits appear. The receiving frame follows the same digit convention. Independent semantic bases would need an explicit transform. Depth d offers 8^d slots at 3d information bits plus framing. The extra axis implements capacity growth. No new computational property follows. Only occupied cells appear in the dictionaries.

## Existing computational graph

[Original audit](prior/address-audit.csv) · [Encoder and decoder](address.py) · [Full codec results](A.txt). Reconstructed all 24 dense 10,000-root fixtures and the 100,000-root stress case from Cycle 100. Every original absolute, backward and two-axis byte count matched exactly. The historical vertical component points backward, while the navigation packet uses forward differences. Zigzag changes length at asymmetric boundaries. Original medians were 1.757, 1.800, 2.559 bytes per link at 10k and 1.995, 2.755, 2.919 at 100k.

New packet measurements below use the first four seeds at 10k and one at 100k. Each unit has a source-local pair in port order, a root catalog and shared primitive semantics. Variable-length packets include a 32-bit access offset per binary node. Fixed spans need no directory. All links were decoded and checked. Navigation expands the first 1,000 roots without executing primitive payloads.

|Ingestion order, 10k|Link B|Snapshot B|Resident estimate B|Traversal ms|Total ms|
|---|---:|---:|---:|---:|---:|
|Fixed byte-aligned|2.000|104,683|104,977|3.79|58.42|
|Absolute variable|1.758|161,453|162,985|5.43|62.08|
|Unsigned earlier-child gap|1.800|162,790|164,330|5.99|64.96|
|Signed scalar offset|2.140|173,744|175,284|7.87|72.33|
|Two-axis vector|2.556|187,189|188,729|11.15|81.57|
|Three-digit sparse vector|3.389|214,119|215,659|13.79|104.18|
|Local block plus escape|2.375|181,382|182,914|5.62|63.88|
|Mixed absolute or gap|1.681|159,014|160,464|7.02|71.62|
|127 common offsets plus escape|2.339|180,589|186,334|6.53|70.40|

Link bytes exclude directory and catalog. Total includes fixture and graph creation, placement, packing, one serialization and navigation. Separate full decode validation is reported outside total. Snapshot includes the navigable packet only. Resident is approximate Python object sizing, excluding allocator overhead and transient encoder state. The sparse codec has three base-64 digits, sufficient for these graphs only. The adaptive dimensional trial is separate.

At 100k fixed consumed 1,049,713 bytes versus 1,265,217 absolute and 1,465,114 two-axis. Allocating frequent children low IDs reduced raw absolute bytes to 1.694, still 1,199,889 bytes once indexed. High fan-in makes small absolute IDs cheap from many distant parents. A stronger blocked decoder could amortize offsets across nodes. This experiment does not establish an optimal native codec. Reordering IDs offline is permitted only with remapping. No persistent foreign handles were present in the codec benchmark.

## Online immutable placement

[Source](placement.py) · [Results](more.txt). Append-only sparse grid over the same DAG. Each proposal tests at most nine adjacent sites then a disjoint overflow row. Compare row-major, a deterministic scrambled permutation, first constituent, midpoint, and the most recently allocated other parent of the first constituent. All 1,000 sampled root words per trial reconstructed exactly. Proxies for co-use and constituent sharing were supplied. They were not learned semantic categories.

|Placement|Site tests|Encoded B/link|Allocation ms|Allocate, save and traverse ms|
|---|---:|---:|---:|---:|
|Sequential|16,150|2.53|18.98|29.19|
|Scrambled|16,153|2.96|19.48|29.26|
|First constituent|140,807|3.33|35.55|45.03|
|Midpoint|65,264|4.55|32.14|43.55|
|Recent co-parent|33,884|3.47|20.29|29.45|

The midpoint rule concentrated insertions onto already popular sites. The distant overflow row amplified displacement cost. This falsifies that particular cheap placement policy. It does not falsify other packing algorithms. The saved Python tuple representation differs from the projected variable-length coding. Timings exclude graph construction here. Learned output-based placement follows in B.

## Drift and reorganization

[Growth experiment](growth.py), four streams. Allocate 10,000 two-link records across 16 uneven regions. Retire 2,500 records, then change the required category of 1,500 survivors. Retirement candidates have no remaining inbound dependencies by construction. This isolates addressing from proof maintenance. A hole is a historical ordinal, not a physical empty object.

|Expanding coordinates|Wrong current labels if used literally|Holes|Links rewritten|Snapshot B|Total ms|
|---|---:|---:|---:|---:|---:|
|Immutable only|1,500|2,500|0|400,977|41.66|
|Immutable with corrected view|0|2,500|0|438,238|40.20|
|Move changed points|0|4,000|7,349|412,794|59.89|
|Rebuild new epoch|0|0|14,970|396,465|66.00|

Selective identification took 0.25 ms, rewrite 14.79 and validation 11.55. Rebuilding took 21.19 rewrite and 11.59 validation. Even the new epoch saved only about 1% relative to the original immutable snapshot. No realized lookup savings paid for relocation here. The movable strategies use a stable external ID, with selective movement appending fresh ordinals. Rebuild reuses ordinals in a new namespace. Real deployment would also pay for epoch tagging and reader migration. No live migration is claimed. Logical target identity is checked on every surviving edge.

With a corrected view the scalar local address took 287,723 snapshot bytes, larger-axis addressing 347,786, hierarchical pages 346,755 and regional digit growth 438,238. Extra dimensions provided stable capacity without rewriting earlier links. Overlapping attributes still require independent views or joint keys. An immutable label provides safe current classification only while its defining invariant remains true.

**Subtraction.** Carry forward a stable ID, source-local outgoing records, a separate payload and optional verified postings. Remove mandatory geometric identity, routine relocation and general dimension growth from the default. Retain reversible positions for causal tests.
