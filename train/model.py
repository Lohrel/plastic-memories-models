"""The student decision model: same contract as Laya, a fraction of the size.

Laya's own weight is its vocabulary: 256k tokens at 768 dimensions is about 197M of its 307M
parameters. We keep every one of those tokens, so every language still works, but store them in
128 dimensions and project up (the ALBERT trick). That plus a 6-layer, 384-wide encoder is roughly
45M parameters.

Inputs and outputs match Laya's: token ids, attention mask, one marker position per option, and a
mask for unused option slots; out comes one logit per option. Keeping the shapes identical means
the Java side is the same code whichever model is loaded.
"""
import torch
import torch.nn as nn

VOCAB = 256_000
MAX_POSITIONS = 256


class StudentDecisionModel(nn.Module):
    def __init__(self, vocab=VOCAB, embed=128, width=384, layers=6, heads=6, ffn=1152, dropout=0.1):
        super().__init__()
        self.token_embedding = nn.Embedding(vocab, embed)
        self.embedding_projection = nn.Linear(embed, width, bias=False)
        self.position_embedding = nn.Embedding(MAX_POSITIONS, width)
        self.embedding_norm = nn.LayerNorm(width)
        self.dropout = nn.Dropout(dropout)
        layer = nn.TransformerEncoderLayer(
            width, heads, ffn, dropout, activation="gelu", batch_first=True, norm_first=True)
        self.encoder = nn.TransformerEncoder(layer, layers, enable_nested_tensor=False)
        self.final_norm = nn.LayerNorm(width)
        # Same head shape as Laya's scorer, so its behaviour transfers.
        self.scorer = nn.Sequential(nn.LayerNorm(width), nn.Linear(width, width), nn.GELU(), nn.Linear(width, 1))

    def forward(self, input_ids, attention_mask, marker_pos, marker_mask):
        positions = torch.arange(input_ids.size(1), device=input_ids.device).unsqueeze(0)
        hidden = self.embedding_projection(self.token_embedding(input_ids)) + self.position_embedding(positions)
        hidden = self.dropout(self.embedding_norm(hidden))
        hidden = self.encoder(hidden, src_key_padding_mask=~attention_mask.bool())
        hidden = self.final_norm(hidden)
        gathered = torch.gather(
            hidden, 1, marker_pos.clamp(min=0).unsqueeze(-1).expand(-1, -1, hidden.size(-1)))
        logits = self.scorer(gathered).squeeze(-1).float()
        # Unused option slots must never win.
        return logits.masked_fill(~marker_mask.bool(), -1e4)

    def parameter_count(self):
        return sum(p.numel() for p in self.parameters())


@torch.no_grad()
def init_embeddings_from_teacher(student, teacher_embedding, rank=128):
    """Start the small embedding table from the teacher's, compressed with an SVD.

    The teacher's 256k x 768 table is factorised to 256k x rank. Random init works too, but this
    starts the student already knowing which tokens are related, which is most of what an
    embedding table is for.
    """
    weights = teacher_embedding.weight.detach().float()
    weights = weights - weights.mean(0, keepdim=True)
    # Randomised SVD: exact decomposition of a 256k x 768 matrix is slow and unnecessary here.
    probe = torch.randn(weights.size(1), rank * 2, device=weights.device)
    sample = weights @ probe
    basis, _ = torch.linalg.qr(sample)
    small = basis.T @ weights
    left, values, _ = torch.linalg.svd(small, full_matrices=False)
    compressed = (basis @ left[:, :rank]) * values[:rank]
    student.token_embedding.weight.copy_(compressed / compressed.std())
    return student
