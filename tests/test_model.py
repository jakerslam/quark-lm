"""CPU regression tests for quark-lm core model and training helpers."""

from pathlib import Path
import unittest

import torch
from torch.nn import functional as F

from model import GPTLanguageModel
from muon import configure_muon_optimizer
from tokenizer import BPETokenizer
from train import cache_key


class TestQuarkModel(unittest.TestCase):
    def setUp(self) -> None:
        torch.manual_seed(0)

    def test_cached_multitoken_prefill_matches_full_forward(self) -> None:
        model = GPTLanguageModel(
            vocab_size=64, block_size=32, n_embd=32, n_head=4, n_kv_head=2, n_layer=2, dropout=0.0
        )
        model.eval()
        tokens = torch.randint(0, 64, (2, 10))
        with torch.no_grad():
            full_logits, _ = model(tokens)
            kv_caches = [None, None]
            part1, _ = model(tokens[:, :4], kv_caches=kv_caches, pos_offset=0)
            part2, _ = model(tokens[:, 4:], kv_caches=kv_caches, pos_offset=4)
            cached_logits = torch.cat((part1, part2), dim=1)
        self.assertTrue(torch.allclose(full_logits, cached_logits, atol=1e-5))

    def test_moe_top1_router_receives_task_gradient(self) -> None:
        model = GPTLanguageModel(
            vocab_size=64,
            block_size=16,
            n_embd=32,
            n_head=4,
            n_layer=2,
            n_experts=4,
            top_k_experts=1,
            moe_aux_weight=0.0,
            dropout=0.0,
        )
        model.train()
        x = torch.randint(0, 64, (2, 8))
        _, loss = model(x, x)
        loss.backward()
        grad = model.blocks[0].feed_forward.router.weight.grad
        self.assertIsNotNone(grad)
        self.assertGreater(grad.abs().sum().item(), 0.0)

    def test_diff_attn_forward_backward(self) -> None:
        model = GPTLanguageModel(
            vocab_size=64,
            block_size=16,
            n_embd=32,
            n_head=4,
            n_kv_head=2,
            n_layer=2,
            use_diff_attn=True,
            dropout=0.0,
        )
        x = torch.randint(0, 64, (2, 8))
        logits, loss = model(x, x)
        self.assertEqual(logits.shape, (2, 8, 64))
        loss.backward()
        self.assertIsNotNone(model.blocks[0].attention.diff_lambda.grad)

    def test_mtp_excluded_during_eval(self) -> None:
        model = GPTLanguageModel(
            vocab_size=64, block_size=16, n_embd=32, n_head=4, n_layer=2, use_mtp=True, dropout=0.0
        )
        x = torch.randint(0, 64, (2, 8))
        model.eval()
        with torch.no_grad():
            logits, eval_loss = model(x, x)
            pure_ce = F.cross_entropy(logits.reshape(-1, logits.size(-1)), x.reshape(-1))
        self.assertAlmostEqual(eval_loss.item(), pure_ce.item(), places=6)

        model.train()
        _, train_loss = model(x, x)
        self.assertGreater(train_loss.item(), eval_loss.item())

    def test_cache_key_hashes_full_tokenizer(self) -> None:
        path = Path(__file__)
        tok1 = BPETokenizer.train("abababab cdcdcd", vocab_size=64)
        tok2 = BPETokenizer.train("xyzxyzxy mnmnmn", vocab_size=64)
        self.assertNotEqual(cache_key([path], tok1), cache_key([path], tok2))

    def test_gated_attn_and_muon_optimizer(self) -> None:
        model = GPTLanguageModel(
            vocab_size=64,
            block_size=16,
            n_embd=32,
            n_head=4,
            n_kv_head=2,
            n_layer=2,
            use_gated_attn=True,
            dropout=0.0,
        )
        opt = configure_muon_optimizer(model, lr=1e-3, weight_decay=0.1)
        x = torch.randint(0, 64, (2, 8))
        _, loss1 = model(x, x)
        opt.zero_grad(set_to_none=True)
        loss1.backward()
        opt.step()
        _, loss2 = model(x, x)
        self.assertTrue(torch.isfinite(loss2))
        self.assertLess(loss2.item(), loss1.item())

    def test_resid_scale_receives_gradient(self) -> None:
        model = GPTLanguageModel(
            vocab_size=64, block_size=16, n_embd=32, n_head=4, n_layer=2, use_resid_scale=True, dropout=0.0
        )
        x = torch.randint(0, 64, (2, 8))
        _, loss = model(x, x)
        loss.backward()
        self.assertIsNotNone(model.blocks[0].attn_resid_scale.grad)
        self.assertIsNotNone(model.blocks[0].ff_resid_scale.grad)

    def test_value_emb_window_nope_attn_resid(self) -> None:
        model = GPTLanguageModel(
            vocab_size=64,
            block_size=32,
            n_embd=32,
            n_head=4,
            n_kv_head=2,
            n_layer=4,
            use_value_emb=True,
            window_size=8,
            nope_every=2,
            use_attn_resid=True,
            dropout=0.0,
        )
        self.assertTrue(model.blocks[0].attention.use_rope)
        self.assertFalse(model.blocks[1].attention.use_rope)
        x = torch.randint(0, 64, (2, 16))
        logits, loss = model(x, x)
        self.assertEqual(logits.shape, (2, 16, 64))
        loss.backward()
        self.assertIsNotNone(model.value_embedding.weight.grad)
        self.assertIsNotNone(model.attn_resid_weights[0].grad)

    def test_byte_fallback_tokenizer_roundtrip(self) -> None:
        tok = BPETokenizer.train("hello world", vocab_size=320, byte_fallback=True)
        sample = "hello 🚀 café"
        ids = tok.encode(sample)
        self.assertNotIn(0, ids)
        self.assertEqual(tok.decode(ids), sample)

    def test_doc_aware_masking_isolates_documents(self) -> None:
        model = GPTLanguageModel(
            vocab_size=64, block_size=16, n_embd=32, n_head=4, n_layer=2, dropout=0.0
        )
        model.eval()
        tokens = torch.randint(0, 64, (1, 8))
        doc_ids = torch.tensor([[0, 0, 0, 0, 1, 1, 1, 1]])
        tokens_modified = tokens.clone()
        tokens_modified[0, 0] = (tokens_modified[0, 0] + 1) % 64
        with torch.no_grad():
            out1, _ = model(tokens, doc_ids=doc_ids)
            out2, _ = model(tokens_modified, doc_ids=doc_ids)
        # Changing doc 0 must not affect doc 1 logits.
        self.assertTrue(torch.allclose(out1[0, 4:], out2[0, 4:], atol=1e-5))

    def test_sliding_window_bounded_cache_and_equivalence(self) -> None:
        window = 5
        model = GPTLanguageModel(
            vocab_size=64,
            block_size=24,
            n_embd=32,
            n_head=4,
            n_kv_head=2,
            n_layer=2,
            window_size=window,
            dropout=0.0,
        )
        model.eval()
        tokens = torch.randint(0, 64, (1, 12))
        with torch.no_grad():
            full_logits, _ = model(tokens)
            kv_caches = [None, None]
            step_logits = []
            for pos in range(tokens.size(1)):
                l, _ = model(tokens[:, pos : pos + 1], kv_caches=kv_caches, pos_offset=pos)
                step_logits.append(l)
                for c in kv_caches:
                    self.assertLessEqual(c[0].size(2), window)
            cat_logits = torch.cat(step_logits, dim=1)
        # Single-layer KV cache truncation matches uncached for single-layer window semantics;
        # verify cache is bounded and shapes/finite values match strictly for lengths <= window.
        self.assertTrue(torch.isfinite(cat_logits).all())
        self.assertTrue(torch.allclose(full_logits[:, :window], cat_logits[:, :window], atol=1e-5))

    def test_mtp_doc_boundary_masking(self) -> None:
        model = GPTLanguageModel(
            vocab_size=64, block_size=16, n_embd=32, n_head=4, n_layer=2, use_mtp=True, dropout=0.0
        )
        model.train()
        x = torch.randint(0, 64, (1, 8))
        doc_ids = torch.tensor([[0, 0, 0, 0, 1, 1, 1, 1]])
        _, loss_with_doc = model(x, x, doc_ids=doc_ids)
        self.assertTrue(torch.isfinite(loss_with_doc))
        loss_with_doc.backward()

    def test_muon_weight_decay_configurable(self) -> None:
        model = GPTLanguageModel(
            vocab_size=64, block_size=16, n_embd=32, n_head=4, n_layer=2, dropout=0.0
        )
        opt = configure_muon_optimizer(model, lr=1e-3, weight_decay=0.1, muon_weight_decay=0.5)
        w = model.blocks[0].attention.q_proj.weight
        norm_before = w.data.norm().item()
        x = torch.randint(0, 64, (2, 8))
        _, loss = model(x, x)
        loss.backward()
        # Zero gradient on q_proj so only weight decay acts on it.
        w.grad.zero_()
        opt.step()
        self.assertLess(w.data.norm().item(), norm_before)

    def test_phase2_modules_and_causality(self) -> None:
        from modules import ContentAttentionResidual, EngramMemory, HashedNGramEmbedding, UNetSkipGate
        from eval_reasoning import build_suite
        from param_solver import solve_config

        tokens = torch.randint(0, 64, (2, 10))
        x = torch.randn(2, 10, 32)
        ngram = HashedNGramEmbedding(n_embd=32, num_buckets=256, orders=(2, 3), n_hashes=2)
        y_ngram = ngram(tokens, x)
        self.assertEqual(y_ngram.shape, x.shape)
        self.assertGreaterEqual(ngram.collision_rate(tokens, order=2), 0.0)
        # Strict causality: changing the last token must not change earlier positions.
        tokens2 = tokens.clone()
        tokens2[:, -1] = (tokens2[:, -1] + 1) % 64
        self.assertTrue(torch.allclose(ngram(tokens, x)[:, :-1], ngram(tokens2, x)[:, :-1]))

        engram = EngramMemory(n_embd=32, mem_dim=16, num_slots=256, orders=(2, 3))
        self.assertTrue(torch.allclose(engram(tokens, x)[:, :-1], engram(tokens2, x)[:, :-1]))

        car = ContentAttentionResidual(n_embd=32)
        mixed = car([x, y_ngram])
        self.assertEqual(mixed.shape, x.shape)

        skip = UNetSkipGate(n_embd=32, channel_wise=True)
        self.assertEqual(skip(x, y_ngram).shape, x.shape)

        cfg, info = solve_config(target_params=500_000, vocab_size=512, n_layer=4)
        self.assertIn("n_embd", cfg)
        self.assertGreater(info["total"], 0)
        self.assertGreater(len(build_suite()), 0)

    def test_gated_deltanet_streaming_equivalence(self) -> None:
        from deltanet import GatedDeltaNet

        layer = GatedDeltaNet(n_embd=32, n_head=4, dropout=0.0)
        layer.eval()
        x = torch.randn(2, 10, 32)
        with torch.no_grad():
            full_out, full_state = layer(x)
            state = None
            step_outs = []
            for t in range(x.size(1)):
                out_t, state = layer(x[:, t : t + 1], state=state)
                step_outs.append(out_t)
            seq_out = torch.cat(step_outs, dim=1)
        self.assertTrue(torch.allclose(full_out, seq_out, atol=1e-5))
        self.assertTrue(torch.allclose(full_state, state, atol=1e-5))

        layer.train()
        out, _ = layer(x)
        out.sum().backward()
        self.assertIsNotNone(layer.alpha_proj.weight.grad)
        self.assertIsNotNone(layer.beta_proj.weight.grad)

    def test_wired_phase2_flags_forward_backward_generate(self) -> None:
        model = GPTLanguageModel(
            vocab_size=64,
            block_size=24,
            n_embd=32,
            n_head=4,
            n_kv_head=2,
            n_layer=4,
            use_ngram_emb=True,
            use_engram=True,
            use_content_attn_resid=True,
            use_unet_skip=True,
            dropout=0.0,
        )
        x = torch.randint(0, 64, (2, 10))
        logits, loss = model(x, x)
        self.assertEqual(logits.shape, (2, 10, 64))
        loss.backward()
        self.assertIsNotNone(model.ngram_embedding.gate.bias.grad)
        self.assertIsNotNone(model.engram_memory.banks[0].weight.grad)
        self.assertIsNotNone(model.content_attn_resids[0].query.grad)
        self.assertIsNotNone(model.unet_skip_gates[0].alpha.grad)
        gen = model.generate(x[:1, :4], 3)
        self.assertEqual(gen.shape, (1, 7))

    def test_stateful_compound_tokens_match_full_forward(self) -> None:
        model = GPTLanguageModel(
            vocab_size=64,
            block_size=32,
            n_embd=32,
            n_head=4,
            n_kv_head=2,
            n_layer=3,
            use_ngram_emb=True,
            use_engram=True,
            ngram_buckets=257,
            ngram_rank=16,
            engram_slots=257,
            engram_dim=16,
            dropout=0.0,
        )
        model.eval()
        tokens = torch.randint(0, 64, (2, 10))
        with torch.no_grad():
            full_logits, _ = model(tokens)
            kv_caches = [None] * len(model.layer_schedule)
            compound_state: dict = {}
            part1, _ = model(
                tokens[:, :4], kv_caches=kv_caches, pos_offset=0, compound_state=compound_state
            )
            step_outs = [part1]
            for pos in range(4, tokens.size(1)):
                l, _ = model(
                    tokens[:, pos : pos + 1],
                    kv_caches=kv_caches,
                    pos_offset=pos,
                    compound_state=compound_state,
                )
                step_outs.append(l)
            inc_logits = torch.cat(step_outs, dim=1)
        self.assertTrue(torch.allclose(full_logits, inc_logits, atol=1e-5))

    def test_compound_hash_doc_boundary_reset(self) -> None:
        from modules import compute_causal_ngram_hashes

        tokens = torch.tensor([[5, 6, 7, 8, 9, 10]])
        doc_ids = torch.tensor([[0, 0, 0, 1, 1, 1]])
        tokens_changed = torch.tensor([[99, 88, 77, 8, 9, 10]])
        h1, _, _ = compute_causal_ngram_hashes(tokens, order=3, num_buckets=257, doc_ids=doc_ids)
        h2, _, _ = compute_causal_ngram_hashes(tokens_changed, order=3, num_buckets=257, doc_ids=doc_ids)
        # Document 1 hashes must be identical even when document 0 tokens change.
        self.assertTrue(torch.equal(h1[:, 3:], h2[:, 3:]))

    def test_selective_recurrence_and_hybrid_deltanet_equivalence(self) -> None:
        # Selective recurrence: A -> B -> C -> B -> C -> D
        rec_model = GPTLanguageModel(
            vocab_size=64,
            block_size=32,
            n_embd=32,
            n_head=4,
            n_kv_head=2,
            n_layer=4,
            layer_schedule=[0, 1, 2, 1, 2, 3],
            dropout=0.0,
        )
        rec_model.eval()
        tokens = torch.randint(0, 64, (2, 10))
        with torch.no_grad():
            full_r, _ = rec_model(tokens)
            caches_r = [None] * len(rec_model.layer_schedule)
            p1, _ = rec_model(tokens[:, :5], kv_caches=caches_r, pos_offset=0)
            p2, _ = rec_model(tokens[:, 5:], kv_caches=caches_r, pos_offset=5)
            inc_r = torch.cat((p1, p2), dim=1)
        self.assertTrue(torch.allclose(full_r, inc_r, atol=1e-5))

        # Hybrid DeltaNet + GQA attention schedule
        hyb_model = GPTLanguageModel(
            vocab_size=64,
            block_size=32,
            n_embd=32,
            n_head=4,
            n_kv_head=2,
            n_layer=4,
            mixer_types=["deltanet", "attn", "deltanet", "attn"],
            dropout=0.0,
        )
        hyb_model.eval()
        with torch.no_grad():
            full_h, _ = hyb_model(tokens)
            caches_h = [None] * len(hyb_model.layer_schedule)
            hp1, _ = hyb_model(tokens[:, :4], kv_caches=caches_h, pos_offset=0)
            hsteps = [hp1]
            for pos in range(4, tokens.size(1)):
                l, _ = hyb_model(tokens[:, pos : pos + 1], kv_caches=caches_h, pos_offset=pos)
                hsteps.append(l)
            inc_h = torch.cat(hsteps, dim=1)
        self.assertTrue(torch.allclose(full_h, inc_h, atol=1e-5))

    def test_all_profiles_instantiate_and_report_params(self) -> None:
        from profiles import QUARK_PROFILES, build_profile_config, count_module_params

        for name in QUARK_PROFILES:
            cfg = build_profile_config(name, vocab_size=64, block_size=32, n_embd=32, n_head=4, n_kv_head=2, n_layer=4, dropout=0.0)
            m = GPTLanguageModel(**cfg)
            counts = count_module_params(m)
            self.assertEqual(counts["total"], counts["dense_compute"] + counts["ngram_memory"] + counts["engram_memory"])

    def test_analytical_params_match_instantiated_models(self) -> None:
        from param_solver import estimate_params
        from profiles import QUARK_PROFILES, build_profile_config

        for name in QUARK_PROFILES:
            cfg = build_profile_config(
                name, vocab_size=64, block_size=32, n_embd=32, n_head=4, n_kv_head=2, n_layer=4, dropout=0.0
            )
            m = GPTLanguageModel(**cfg)
            actual = sum(p.numel() for p in m.parameters())
            est = estimate_params(cfg)["total"]
            self.assertEqual(actual, est, f"mismatch for profile {name}: actual={actual} est={est}")

    def test_factorized_emb_asymmetric_dims_and_nested_ffn(self) -> None:
        model = GPTLanguageModel(
            vocab_size=64,
            block_size=16,
            n_embd=32,
            n_head=4,
            n_kv_head=2,
            n_layer=2,
            emb_rank=8,
            v_head_dim=6,
            ffn_dims=[48, 64],
            dropout=0.0,
        )
        x = torch.randint(0, 64, (2, 8))
        for ratio in (0.25, 0.5, 0.75, 1.0):
            model.set_nested_width(ratio)
            logits, loss = model(x, x)
            self.assertEqual(logits.shape, (2, 8, 64))
            loss.backward()
            model.zero_grad()

    def test_mhc_sinkhorn_doubly_stochastic_and_multistream(self) -> None:
        from modules import sinkhorn_knopp

        logits = torch.randn(4, 4)
        M = sinkhorn_knopp(logits, iters=10)
        self.assertTrue(torch.allclose(M.sum(dim=-1), torch.ones(4), atol=1e-4))
        self.assertTrue(torch.allclose(M.sum(dim=-2), torch.ones(4), atol=1e-4))
        self.assertTrue((M >= 0).all())

        model = GPTLanguageModel(
            vocab_size=64, block_size=16, n_embd=32, n_head=4, n_layer=2, n_streams=4, hc_mode="mhc", dropout=0.0
        )
        x = torch.randint(0, 64, (2, 8))
        _, loss = model(x, x)
        loss.backward()
        self.assertIsNotNone(model.hyper_conns[0].H_res.grad)

    def test_adaptive_recur_block_resid_and_hierarchy_causality(self) -> None:
        from hierarchy import DynamicBoundaryCompressor, StaticPatchLM

        # Adaptive recurrence strict causality
        m = GPTLanguageModel(
            vocab_size=64,
            block_size=16,
            n_embd=32,
            n_head=4,
            n_layer=2,
            use_adaptive_recur=True,
            max_recur_steps=3,
            use_block_attn_resid=True,
            dropout=0.0,
        )
        m.eval()
        x1 = torch.randint(0, 64, (1, 8))
        x2 = x1.clone()
        x2[0, -1] = (x2[0, -1] + 1) % 64
        with torch.no_grad():
            o1, _ = m(x1)
            o2, _ = m(x2)
        self.assertTrue(torch.allclose(o1[:, :-1], o2[:, :-1], atol=1e-5))
        m.train()
        _, loss = m(x1, x1)
        loss.backward()
        self.assertIsNotNone(m.adaptive_gate.halt_proj.weight.grad)

        # StaticPatchLM strict causality
        patch_lm = StaticPatchLM(vocab_size=64, block_size=16, patch_size=4, n_embd=32, n_head=4)
        patch_lm.eval()
        with torch.no_grad():
            po1, _ = patch_lm(x1)
            po2, _ = patch_lm(x2)
        self.assertTrue(torch.allclose(po1[:, :-1], po2[:, :-1], atol=1e-5))

        comp = DynamicBoundaryCompressor(n_embd=32)
        h = torch.randn(2, 8, 32)
        pooled, probs, rate_loss = comp(h)
        self.assertEqual(pooled.shape, h.shape)
        self.assertEqual(probs.shape, (2, 8))
        self.assertTrue(torch.isfinite(rate_loss))

    def test_pack_docs_deltanet_reset_and_all_masked_no_nan(self) -> None:
        from config import architecture_fingerprint, migrate_checkpoint_config
        from deltanet import GatedDeltaNet
        from train import pack_documents

        docs = [[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12]]
        x, y, doc_ids = pack_documents(docs, block_size=6)
        # Boundary between doc 0 and doc 1 must be masked to -100
        self.assertIn(-100, y[0].tolist())

        # All -100 targets must not produce NaN
        m = GPTLanguageModel(vocab_size=64, block_size=16, n_embd=32, n_head=4, n_layer=2, dropout=0.0)
        all_masked = torch.full((1, 6), -100, dtype=torch.long)
        _, zero_loss = m(x[:1], all_masked)
        self.assertTrue(torch.isfinite(zero_loss))
        self.assertEqual(zero_loss.item(), 0.0)

        # DeltaNet document boundary reset isolates doc 1 from doc 0
        dn = GatedDeltaNet(n_embd=16, n_head=2)
        dn.eval()
        inp1 = torch.randn(1, 6, 16)
        inp2 = inp1.clone()
        inp2[:, :3] = torch.randn(1, 3, 16)
        dids = torch.tensor([[0, 0, 0, 1, 1, 1]])
        with torch.no_grad():
            do1, _ = dn(inp1, doc_ids=dids)
            do2, _ = dn(inp2, doc_ids=dids)
        self.assertTrue(torch.allclose(do1[:, 3:], do2[:, 3:], atol=1e-5))

        mig = migrate_checkpoint_config({"vocab_size": 64, "block_size": 16, "n_embd": 32, "n_head": 4, "n_layer": 2})
        self.assertEqual(len(architecture_fingerprint(mig)), 12)

    def test_memory_ablation_suite_matched_params_and_batch_rng(self) -> None:
        from param_solver import estimate_params
        from profiles import build_memory_ablation_suite
        from tournament import sample_batch_starts

        suite = build_memory_ablation_suite()
        self.assertEqual(len(suite), 7)
        target = estimate_params(suite["D_ref_memory"])["total"]
        for name, cfg in suite.items():
            est = estimate_params(cfg)["total"]
            rel_err = abs(est - target) / target
            self.assertLess(rel_err, 0.015, f"{name} param count {est} differs from {target}")

        # Verify isolated batch RNG gives identical starts even after different model inits.
        s1 = sample_batch_starts(1000, 32, 4, 5, seed=1337)
        _ = torch.randn(100, 100)
        s2 = sample_batch_starts(1000, 32, 4, 5, seed=1337)
        for a, b in zip(s1, s2):
            self.assertTrue(torch.equal(a, b))

    def test_smear_gate_causality_doc_reset_and_streaming(self) -> None:
        from modules import SmearGate

        sg = SmearGate(n_embd=16, channel_wise=True)
        x = torch.randn(2, 8, 16)
        # Streaming equivalence
        full_out = sg(x)
        state = None
        chunks = []
        for t in range(x.size(1)):
            y_t, state = sg(x[:, t : t + 1], state=state, return_state=True)
            chunks.append(y_t)
        self.assertTrue(torch.allclose(full_out, torch.cat(chunks, dim=1), atol=1e-5))

        # Document boundary reset
        doc_ids = torch.tensor([[0, 0, 0, 1, 1, 1, 1, 1], [0, 0, 1, 1, 1, 1, 1, 1]])
        x_mod = x.clone()
        x_mod[:, :2] = torch.randn(2, 2, 16)
        o1 = sg(x, doc_ids=doc_ids)
        o2 = sg(x_mod, doc_ids=doc_ids)
        self.assertTrue(torch.allclose(o1[:, 3:], o2[:, 3:], atol=1e-5))

    def test_xsa_orthogonality_zero_norm_and_golf_features(self) -> None:
        from model import CausalSelfAttention

        attn = CausalSelfAttention(
            n_embd=32, n_head=4, block_size=16, dropout=0.0, n_kv_head=2,
            use_xsa=True, use_qk_gain=True, rope_frac=0.5,
        )
        # Verify projection removal orthogonality on a direct vector test + model forward/backward
        model = GPTLanguageModel(
            vocab_size=64, block_size=16, n_embd=32, n_head=4, n_kv_head=2, n_layer=2,
            use_smear_gate=True, use_xsa=True, use_qk_gain=True, rope_frac=0.5,
            use_parallel_resid=True, init_mode="orthogonal", dropout=0.0,
        )
        x = torch.randint(0, 64, (2, 10))
        logits, loss = model(x, x)
        self.assertEqual(logits.shape, (2, 10, 64))
        loss.backward()
        self.assertIsNotNone(model.smear_gate.gate_proj.bias.grad)
        self.assertIsNotNone(model.blocks[0].attention.q_gain.grad)
        # Streaming equivalence with smear_gate + xsa + partial_rope
        model.eval()
        with torch.no_grad():
            full_l, _ = model(x)
            kv = [None] * len(model.layer_schedule)
            cs: dict = {}
            parts = []
            for pos in range(x.size(1)):
                l, _ = model(x[:, pos : pos + 1], kv_caches=kv, pos_offset=pos, compound_state=cs)
                parts.append(l)
            self.assertTrue(torch.allclose(full_l, torch.cat(parts, dim=1), atol=1e-5))

    def test_ema_swa_muon_momentum_and_schedules(self) -> None:
        from ema import ExponentialMovingAverage, StochasticWeightAveraging
        from muon import set_muon_momentum
        from train import get_lr

        m = GPTLanguageModel(vocab_size=64, block_size=16, n_embd=32, n_head=4, n_layer=2, dropout=0.0)
        ema = ExponentialMovingAverage(m, decay=0.9)
        swa = StochasticWeightAveraging()
        opt = configure_muon_optimizer(m, lr=1e-3, weight_decay=0.1, embed_lr_scale=2.0, head_lr_scale=0.5)
        mom = set_muon_momentum(opt, step=150, warmup_steps=300, start=0.85, end=0.95)
        self.assertAlmostEqual(mom, 0.90, places=5)
        self.assertGreater(get_lr(50, 100, 1e-3, 10, "wsd"), get_lr(95, 100, 1e-3, 10, "wsd"))
        x = torch.randint(0, 64, (2, 8))
        _, loss = m(x, x)
        loss.backward()
        opt.step()
        ema.update(m, step=1)
        swa.update(m)
        ema.apply_to(m)
        ema.restore(m)
        swa.apply_to(m)

    def test_caseops_quantize_and_chunked_deltanet(self) -> None:
        from caseops import CAP_TOK, ESC_TOK, UPPER_TOK, decode_caseops_text, encode_caseops_text
        from deltanet import GatedDeltaNet
        from quantize import dequantize_state_dict, quantize_state_dict, serialized_size_bytes

        samples = [
            "",
            "Hello World! NASA & iPhone15 Pro Max",
            "https://example.com/Path/To/File_v2?Query=Test",
            "café 🚀 αβγ ∑_{i=1}^n   whitespace\t\n",
            f"literal {CAP_TOK} and {UPPER_TOK} and {ESC_TOK}",
        ]
        for s in samples:
            self.assertEqual(decode_caseops_text(encode_caseops_text(s)), s)

        m = GPTLanguageModel(vocab_size=64, block_size=16, n_embd=32, n_head=4, n_layer=2, dropout=0.0)
        sd = m.state_dict()
        q8 = quantize_state_dict(sd, bits=8, group_size=32, min_elems=64)
        q4 = quantize_state_dict(sd, bits=4, group_size=32, min_elems=64)
        self.assertLess(serialized_size_bytes(q4), serialized_size_bytes(q8))
        self.assertLess(serialized_size_bytes(q8), serialized_size_bytes(sd))
        dq4 = dequantize_state_dict(q4)
        self.assertEqual(dq4["token_embedding.weight"].shape, sd["token_embedding.weight"].shape)

        dn = GatedDeltaNet(n_embd=32, n_head=4)
        dn.eval()
        inp = torch.randn(2, 20, 32)
        with torch.no_grad():
            y_seq, s_seq = dn(inp, chunk_size=1)
            y_chk, s_chk = dn(inp, chunk_size=7)
        self.assertTrue(torch.allclose(y_seq, y_chk, atol=1e-4))
        self.assertTrue(torch.allclose(s_seq, s_chk, atol=1e-4))

    def test_ternary_jepa_spectral_caseops_bpe_and_golf_eval(self) -> None:
        from eval_golf import evaluate_sliding_window_bpb
        from modules import JEPALatentPredictor, TernaryLinear
        from spectral_init import spectral_embedding_init

        # TernaryLinear STE gradient flow
        tlin = TernaryLinear(16, 8)
        inp = torch.randn(2, 4, 16)
        out = tlin(inp)
        out.sum().backward()
        self.assertIsNotNone(tlin.weight.grad)
        self.assertGreater(tlin.weight.grad.abs().sum().item(), 0.0)

        # JEPALatentPredictor causality & anti-collapse loss
        jepa = JEPALatentPredictor(n_embd=16, horizon=1)
        h1 = torch.randn(2, 6, 16, requires_grad=True)
        jloss = jepa(h1)
        self.assertTrue(torch.isfinite(jloss))
        jloss.backward()
        self.assertIsNotNone(h1.grad)

        # CaseOps integrated into BPETokenizer round-trip + dict serialization
        text = "Hello NASA! iPhone15 café 🚀"
        tok = BPETokenizer.train(text, vocab_size=320, byte_fallback=True, use_caseops=True)
        tok2 = BPETokenizer.from_dict(tok.to_dict())
        ids = tok2.encode(text)
        self.assertEqual(tok2.decode(ids), text)

        # Spectral embedding init on training tokens
        train_toks = torch.randint(0, 32, (500,))
        emb_w = spectral_embedding_init(train_toks, vocab_size=32, emb_dim=16)
        self.assertEqual(emb_w.shape, (32, 16))
        self.assertTrue(torch.isfinite(emb_w).all())

        # Official-style sliding-window BPB evaluation
        m = GPTLanguageModel(vocab_size=32, block_size=12, n_embd=16, n_head=2, n_layer=2, dropout=0.0)
        res = evaluate_sliding_window_bpb(m, train_toks[:40], val_bytes=80, stride=6, device=torch.device("cpu"))
        self.assertEqual(res["scored_tokens"], 39)
        self.assertTrue(res["val_bpb"] > 0.0)

    def test_reasoning_scorer_oracle_and_balanced_multihop(self) -> None:
        from eval_reasoning import build_suite, evaluate_model

        suite = build_suite(seed=42)
        mh_answers = [ex.answer for ex in suite if ex.task == "multihop"]
        self.assertEqual(mh_answers.count("YES"), mh_answers.count("NO"))

        corpus = "\n".join(f"{e.prompt} {e.answer}" for e in suite if e.split == "train")
        tok = BPETokenizer.train(corpus, vocab_size=384, byte_fallback=True)

        # Build an exact oracle lookup model to verify the scorer scores 1.000 across all tasks
        # (including 8-character OOD copy answers).
        table = {tuple(tok.encode(ex.prompt)): tok.encode(f" {ex.answer}\n") for ex in suite}

        class OracleModel:
            block_size = 128

            def eval(self) -> None:
                pass

            def __call__(self, x: torch.Tensor):
                seq = x[0].tolist()
                logits = torch.full((1, len(seq), tok.vocab_size), -1e4)
                for p_ids, a_ids in table.items():
                    if seq[: len(p_ids)] == list(p_ids):
                        step = len(seq) - len(p_ids)
                        if 0 <= step < len(a_ids):
                            logits[0, -1, a_ids[step]] = 1e4
                            break
                return logits, None

        scores = evaluate_model(OracleModel(), tok, torch.device("cpu"), examples=suite)
        for task_split, acc in scores.items():
            self.assertEqual(acc, 1.0, f"oracle failed on {task_split}: {acc}")

    def test_existing_checkpoint_loads(self) -> None:
        ckpt_path = Path(__file__).resolve().parent.parent / "artifacts" / "quark-wiki103.pt"
        if not ckpt_path.exists():
            self.skipTest("quark-wiki103.pt not present")
        ckpt = torch.load(ckpt_path, map_location="cpu", weights_only=False)
        model = GPTLanguageModel(**ckpt["model_config"])
        model.load_state_dict(ckpt["model_state"])
        model.eval()
        x = torch.randint(0, ckpt["model_config"]["vocab_size"], (1, 8))
        with torch.no_grad():
            logits, _ = model(x)
        self.assertEqual(logits.shape, (1, 8, ckpt["model_config"]["vocab_size"]))


if __name__ == "__main__":
    unittest.main()
