# Logprob classification engine (PyTorch)
import torch

class LogprobClassifier:
    def __init__(self, model, tokenizer, pos_token="Yes", neg_token="No"):
        self.model = model
        self.tokenizer = tokenizer
        self.pos_id = tokenizer.encode(pos_token, add_special_tokens=False)[0]
        self.neg_id = tokenizer.encode(neg_token, add_special_tokens=False)[0]

    @torch.inference_mode()
    def predict_probability(self, prompt: str) -> float:
        inputs = self.tokenizer(prompt, return_tensors="pt").to(self.model.device)

        # One forward pass over the prompt, no autoregressive decoding loop
        outputs = self.model(**inputs)
        next_token_logits = outputs.logits[0, -1, :] # Logits at the final token position

        pos_logit = next_token_logits[self.pos_id]
        neg_logit = next_token_logits[self.neg_id]

        # Normalized continuous score in [0.0, 1.0]
        prob_violation = torch.sigmoid(pos_logit - neg_logit).item()
        return prob_violation
