# A small language model, built to learn from

This project keeps the transformer and training loop in PyTorch code you can read. It uses PyTorch for tensor math and automatic differentiation, but it starts with random weights and does not load a pretrained model.

The next version has three stages:

1. **Pretraining:** learn next-token patterns from the complete Shakespeare text and WikiText-2's Wikipedia articles.
2. **Instruction tuning:** continue from the pretraining checkpoint on a small sample of prompt/answer data. The loss is applied to answer tokens, so this stage teaches the model how to respond.
3. **Generation:** compare the base and instruction-tuned checkpoints on the same prompts.

The model is still small and educational. It will learn some useful language patterns, but it will make mistakes and will not reason like a large assistant.

## Run the stages on macOS

PyTorch automatically uses Apple MPS when available.

```sh
cd "/Users/jay/Document (Lcl)/Coding/tiny-llm"
python3 download_data.py
python3 train.py
python3 train_sft.py
python3 generate.py
```

The pretraining defaults use a 512-token BPE vocabulary, a 256-token context, and a roughly 1.9-million-parameter transformer. The training text combines Shakespeare with WikiText-2. WikiText validation text measures pretraining progress; its test file is kept out of training and validation. Instruction tuning combines the hand-written examples in `data/instructions.jsonl` with a deterministic 1,000-example sample of Dolly 15k.

Compare before and after instruction tuning:

```sh
python3 generate.py --checkpoint artifacts/mixed-pretrain.pt --prompt $'User: Explain what a variable is.\nAssistant:'
python3 generate.py --checkpoint artifacts/instruction-tuned.pt --prompt $'User: Explain what a variable is.\nAssistant:'
```

You can edit or add examples in `data/instructions.jsonl` and run `python3 train_sft.py` again. Keep some examples out of training if you want a more honest check of whether the model learned the response pattern.

The current run is intentionally tiny. It demonstrates how the stages fit together, but generated answers may still be garbled. If training loss keeps falling while validation loss rises, the model is memorizing its examples; use that signal to stop or change the data.

## What each file teaches

- `tokenizer.py`: a basic character tokenizer and a BPE tokenizer that repeatedly merges frequent adjacent pieces.
- `model.py`: token and position embeddings, masked self-attention, feed-forward layers, and next-token prediction.
- `train.py`: mixed-corpus pretraining, validation loss, AdamW updates, and checkpoint saving.
- `train_sft.py`: prompt/answer formatting and loss masking so only answer tokens are scored.
- `generate.py`: autoregressive sampling from a saved checkpoint.
- `download_data.py`: downloads and extracts the small tutorial corpora, then prepares the Dolly sample.

## Data sources

- [Project Gutenberg eBook 100](https://www.gutenberg.org/ebooks/100) supplies Shakespeare's complete works text; Gutenberg lists it as public domain in the USA.
- [WikiText-2](https://huggingface.co/datasets/Salesforce/wikitext) supplies Wikipedia-derived articles. Its dataset card lists CC BY-SA and GFDL licensing; preserve attribution and those terms if you share derived data or artifacts.
- [Dolly 15k](https://huggingface.co/datasets/databricks/databricks-dolly-15k) supplies instruction-following examples across answering, summarizing, classifying, and writing. Databricks licenses it under CC BY-SA 3.0; include attribution and share-alike terms if you redistribute the dataset or derived material.

## Optional environment setup

If you want a virtual environment:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

