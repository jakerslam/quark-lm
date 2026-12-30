# Mechanisms and their limits

Each row summarizes a primary work. Limitations and proposed uses are my interpretations.

Semantic proximity spreads graded excitation implicitly. Association strength biases access, with no obligatory learning rule. Fan-out and false associations motivate a limited proposal queue. [Primary work](https://openurl.ebsco.com/contentitem/pdh%3A1976-03421-001?crl=f&id=ebsco%3Apdh%3A1976-03421-001&sid=ebsco%3Aplink%3Ascholar)

Explicit word senses and labeled paths support intersection search. New links alter reachability. Shared labels can conflate meanings. Keep relation direction and role identity. [Primary work](https://onlinelibrary.wiley.com/doi/10.1002/bs.3830120511)

Distributed patterns become attractors through synaptic storage. Local updates retrieve an implicit completion from partial cues. Spurious minima motivate checking every recalled candidate. [Primary work](https://pmc.ncbi.nlm.nih.gov/articles/PMC346238/)

A learned scalar scores joint configurations. Inference searches low energy states, often approximately. Learning reshapes the landscape. Energy can rank candidates but carries no proof semantics. [Primary work](https://yann.lecun.org/exdb/publis/pdf/lecun-06.pdf#page=1)

Explicit variables and local factors replace a global table. Sum-product reuses partial marginalizations. Parameters require separate estimation. Use exact tree messages where conditional independence is defensible. [Primary work](https://people.cs.pitt.edu/~milos/courses/cs3750-Spring2020/Readings/Graphical_models/factor_graphs_inference_1998.pdf#page=1)

Gaussian messages propagate local beliefs on cyclic graphs. The paper establishes correct means conditional on convergence under its assumptions. Learning is external. Avoid generalizing this guarantee to arbitrary feedback. [Primary work](https://pubmed.ncbi.nlm.nih.gov/11570995/)

Learned message and update functions aggregate neighbors into implicit states. Local receptive fields limit each round. Training shapes predictions. Aggregation can discard binding identity. Preserve keyed operands. [Primary work](https://proceedings.mlr.press/v70/gilmer17a.html)

MINERVA learns a query-conditioned policy over explicit labeled edges from terminal rewards. Sampling restricts paths. Sparse rewards can reward accidental routes. Compare against last-success routing. [Primary work](https://arxiv.org/abs/1711.05851)

DeepProbLog combines learned neural predicates with explicit probabilistic programs. Query grounding restricts proofs. Training updates parameters. Grounding cost and dependence assumptions motivate explicit evidence lineage. [Primary work](https://www.sciencedirect.com/science/article/pii/S0004370221000552)

Soar represents working memory and productions explicitly. Impasses create subgoals and chunking retains results of subproblem solving. Accumulated matches can cost more. Charge chunk maintenance. [Primary work](https://www.sciencedirect.com/science/article/pii/0004370287900506)

Active inference uses a generative model and preferred outcomes to update beliefs and policies. Model parameters shape future beliefs. Approximate inference and misspecification limit conclusions. Value questions by expected discrimination. [Primary work](https://pubmed.ncbi.nlm.nih.gov/27870614/)

DreamCoder learns reusable executable abstractions and a recognition model guiding program search. Compression changes future proposals. Grammar bias and training costs demand a conventional synthesis control. [Primary work](https://arxiv.org/abs/2006.08381)

Imitation learns branch decisions over explicit partial solutions. Prioritization reduces search when incumbent bounds help. Distribution shifts threaten learned pruning. Keep admissible bounds independent. [Primary work](https://proceedings.neurips.cc/paper_files/paper/2014/hash/533d190f5aa2926b2a8a30c8bea0e05d-Abstract.html)

Diffusion-LM learns denoising over continuous token representations. Iterative refinement steers a global proposal and can require many passes. Recompute only changed proof obligations where possible. [Primary work](https://arxiv.org/abs/2205.14217)

Mask-Predict learns conditional token distributions and remasks low-confidence positions. This restricts refinement but a confident mistake can persist. Reopen dependencies on contradiction. [Primary work](https://ai.meta.com/research/publications/mask-predict-parallel-decoding-of-conditional-masked-language-models/)
