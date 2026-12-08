"""Prepare or run the three approved encoders on locally extracted business paragraphs."""
import argparse
import os
from pathlib import Path
import tempfile

MODELS = {
    "bge": ("BAAI/bge-base-en-v1.5", "70e8c52057794ed37381f7da00a03097927500a7"),
    "e5": ("intfloat/e5-large-v2", "b322e09026e4ea05f42beadf4d661fb4e101d311"),
    "gte": ("thenlper/gte-base", "7cb59c7765dcf58720e0e63bdbbf8c10cbba8668"),
}


def prepare(dest, name):
    import requests
    repo, revision = MODELS[name]
    info = requests.get(f"https://huggingface.co/api/models/{repo}/revision/{revision}", timeout=40)
    info.raise_for_status()
    meta = info.json()
    assert meta["sha"] == revision
    files = {entry["rfilename"] for entry in meta["siblings"]}
    required = {"config.json", "tokenizer.json", "tokenizer_config.json", "vocab.txt",
                "special_tokens_map.json", "README.md"} & files
    required.add("model.safetensors" if "model.safetensors" in files else "pytorch_model.bin")
    dest.mkdir(parents=True, exist_ok=True)
    for filename in sorted(required):
        target = dest / filename
        if target.exists():
            continue
        url = f"https://huggingface.co/{repo}/resolve/{revision}/{filename}"
        with requests.get(url, stream=True, timeout=(40,180)) as res:
            res.raise_for_status()
            partial = target.with_suffix(target.suffix+".part")
            with partial.open("wb") as f:
                for chunk in res.iter_content(1024*1024):
                    f.write(chunk)
            partial.replace(target)
    print(name, revision, "downloaded", flush=True)


def encode(dest, name, features, changed=None):
    import numpy as np
    import pandas as pd
    import torch
    from transformers import AutoModel, AutoTokenizer
    frame = pd.read_parquet(features)
    torch.manual_seed(401)
    torch.set_num_threads(min(6, torch.get_num_threads()))
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = AutoModel.from_pretrained(dest, local_files_only=True).eval().to(device)
    tok = AutoTokenizer.from_pretrained(dest, local_files_only=True)
    vectors = []
    # Symmetric document similarity. BGE and GTE need no retrieval query instruction.
    # E5's model card specifies query: on BOTH sides for symmetric similarity.
    prefix = tok.encode("query: ", add_special_tokens=False) if name == "e5" else []
    indices=range(len(frame)) if changed is None else np.flatnonzero(frame.stock_id.isin(changed))
    for i in indices:
        txt=frame.business.iloc[i]
        tokens = tok.encode(txt, add_special_tokens=False, truncation=False, verbose=False)
        size = 256 - 2 - len(prefix)
        chunks = [tokens[i:i+size] for i in range(0,len(tokens),size)] or [[]]
        emb = []
        with torch.inference_mode():
            for start in range(0,len(chunks),8):
                seqs = [[tok.cls_token_id]+prefix+c+[tok.sep_token_id] for c in chunks[start:start+8]]
                batch = tok.pad({"input_ids":seqs},padding=True,return_tensors="pt").to(device)
                h = model(**batch).last_hidden_state
                mask = batch.attention_mask.unsqueeze(-1)
                x = h[:,0] if name == "bge" else (h*mask).sum(1)/mask.sum(1)
                emb.extend(torch.nn.functional.normalize(x).cpu().numpy())
        v = np.average(emb,axis=0,weights=[max(1,len(c)) for c in chunks])
        vectors.append(v/max(np.linalg.norm(v),1e-12))
    target=features.parent/(name+".npy")
    if changed is None:
        result=np.array(vectors)
    else:
        result=np.load(target)
        result[indices]=vectors
    np.save(target,result)
    print(name,device,len(vectors),"documents encoded",flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action",choices=["prepare","encode"])
    parser.add_argument("--cache",type=Path,required=True)
    parser.add_argument("--features",type=Path)
    parser.add_argument("--names",nargs="+",default=list(MODELS))
    parser.add_argument("--changed",nargs="+")
    args = parser.parse_args()
    for name in args.names:
        dest = args.cache / MODELS[name][1]
        if args.action == "prepare":
            prepare(dest,name)
        else:
            encode(dest,name,args.features,args.changed)

