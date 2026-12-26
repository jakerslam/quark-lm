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
