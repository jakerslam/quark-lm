# Primary research extending [Foundations 97](../f97/literature.md)

|Source|Mechanism and demonstrated setting|Cost, assumption and proposed decision for Quark|
|---|---|---|
|[Watts–Strogatz](https://www.nature.com/articles/30918)|Rewire lattice edges to retain triangles while reducing mean hops|Global distances require many searches. Uniform rewiring supplies no destination signs. Measure local delivery.|
|[Kleinberg](https://www.nature.com/articles/35022643?trk=article-ssr-frontend-pulse_little-text-block)|Inverse-power contacts matched to volume growth permit efficient decentralized grid routing|Requires coordinates and the right distribution. Shuffle coordinates to test supplied geometry.|
|[Barrat et al.](https://doi.org/10.1073/pnas.0400087101)|Node strength sums incident traffic and exposes weighted hubs|Heavy utilization can reflect congestion. Track concentration separately from degree.|
|[Ravasz et al.](https://pubmed.ncbi.nlm.nih.gov/12202830/)|Nested modules reconcile local clustering and large hubs in metabolic graphs|Partition and hub costs depend on scale. Check removal of busiest nodes.|
|[Gong and van Leeuwen](https://iopscience.iop.org/article/10.1209/epl/i2003-10287-7/meta)|Coupled nonlinear units and local rewiring can organize short paths|Dynamics and update policy supply the bias. Compare equal-edge random rewiring.|
|[Structural plasticity](https://arxiv.org/abs/1912.12047)|Sparse synaptic replacement on neuromorphic hardware changes available connections|Hardware and activity statistics constrain results. Charge rewiring and retain rollback.|
|[Sparse experts](https://arxiv.org/abs/1701.06538)|A trained gate executes a subset of expert functions|Router scans and load imbalance cost time. Count every inspected edge.|
|[Graves ACT](https://arxiv.org/abs/1603.08983)|Recurrent state accumulates halting mass with a ponder penalty|Learned stopping can terminate early in error. Prefer verified stopping.|
|[Universal Transformer](https://arxiv.org/abs/1807.03819)|Repeated shared transformations refine positions with optional adaptive depth|Attention still costs per round. Compare a fixed operator with explicit termination.|
|[Deep equilibrium](https://arxiv.org/abs/1909.01377)|Root finding targets a fixed point of a tied transformation|Solver iterations and stability matter. Distinguish goal satisfaction from stasis.|
|[Neural execution](https://arxiv.org/abs/1910.10593)|Message passing imitates graph algorithm traces|Supervision supplies execution bias. Keep exact relaxation as comparator.|
|[Liquid state machines](https://people.engr.tamu.edu/rgutier/web_courses/cpsc636_s10/maas2002liquidStateMachines.pdf#page=1)|Recurrent reservoirs separate input histories for trained readout|Finite fading memory loses old evidence. Keep exact state if it affects validity.|
|[Kinouchi–Copelli](https://www.nature.com/articles/nphys289)|Excitable branching networks exhibit peak response range near criticality|Dynamic range gives no proof of algorithmic correctness. Monitor propagation gain.|
|[Diffusion maps](https://www.sciencedirect.com/science/article/pii/S1063520306000546)|Eigenvectors of Markov operators encode multi-step similarity|Spectral setup and drift are expensive. Use proximity for proposals only.|
|[LLaDA](https://proceedings.neurips.cc/paper_files/paper/2025/hash/48b383b24230e0e6e649d9c98dae4d8c-Abstract-Conference.html)|Masked diffusion repeatedly reconstructs token configurations|Many denoising passes and supplied training data. Recheck only obligations affected by a change.|
|[Amortized inference](https://web.stanford.edu/~ngoodman/papers/amortized_inference.pdf#page=1)|Reuse estimates from previous queries to reduce future inference work|Bias under distribution shift. Report acquisition and expiry.|
|[Options](https://www.sciencedirect.com/science/article/pii/S0004370299000521)|Initiation, policy and termination define semi-Markov actions|Each option still incurs primitive duration. Charge the full trace.|
|[Soar](https://files.eric.ed.gov/fulltext/ED275301.pdf#page=2)|Chunking compiles subgoal resolutions into productions|Matching accumulated productions can dominate savings. Count failed matches.|
|[Explanation-based generalization](https://link.springer.com/content/pdf/10.1023/A%3A1022691120807.pdf#page=1)|Regress a proof through domain rules to extract sufficient conditions|Depends on sound theory and guards. Revalidate dependencies on mutation.|
|[Partial evaluation](https://www.jstage.jst.go.jp/article/jssst/21/5/21_5_343/_article/-char/en)|Specialize a program on static inputs to obtain residual code|Compilation and code growth must pay back. Benchmark ordinary specialization.|
|[RigL](https://proceedings.mlr.press/v119/evci20a/evci20a.pdf#page=1)|Gradient-informed sparse rewiring at fixed connectivity budget|Dense update signals and training cost matter. Match degree and update budgets.|
|[DreamCoder](https://arxiv.org/abs/2006.08381)|Bayesian program compression and recognition improve subsequent synthesis|Grammar and training supply inductive biases. Compare ordinary library learning.|
|[Hopfield](https://authors.library.caltech.edu/records/w41x7-8bn13)|Symmetric interactions under asynchronous updates support attractor recall|Spurious minima and update assumptions limit directed transfer. Require replay.|
|[Energy-based models](https://cs.nyu.edu/~yann/2010f-G22-2565-001/diglib/lecun-06.pdf#page=1)|Inference minimizes learned compatibility energy|Optimization may be global and uncalibrated. Use scores for ordering.|
|[Fagiolo](https://arxiv.org/abs/physics/0612169)|Directed triangle counts distinguish motifs by orientation|Computing clustering can be expensive. Report direction and reachability alongside it.|

The strongest common design test is to hold the computation fixed, change the connections, then remove the routing information. A shortcut has three separate prices, finding it, executing it and maintaining its validity. The pilot therefore uses exact graph algorithms and procedural chunks before considering a trained recurrent model.
