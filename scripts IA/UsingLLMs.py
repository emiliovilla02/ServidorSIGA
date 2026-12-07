import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

GEMMA_PATH = "C:\\Users\\nahom\\Documents\\IA Generativa\\TALLER-LLM\\gemma-2b-it"


class UseLLM:
    def __init__(self, model_path: str = GEMMA_PATH):
        self.model_path = model_path
        self.tokenizer = AutoTokenizer.from_pretrained(self.model_path)
        self.model = AutoModelForCausalLM.from_pretrained(
            self.model_path,
            dtype=torch.float32,
        ).to("cpu")

    def generate_text(self, prompt: str, max_new_tokens: int = 256) -> str:
        messages = [
            {"role": "user", "content": prompt},
        ]

        text = self.tokenizer.apply_chat_template(
            messages,
            add_generation_prompt=True,
            tokenize=False,
        )

        inputs = self.tokenizer(
            text,
            return_tensors="pt",
            add_special_tokens=False,
        ).to(self.model.device)

        outputs = self.model.generate(**inputs, max_new_tokens=max_new_tokens)

        response = self.tokenizer.decode(
            outputs[0][inputs["input_ids"].shape[-1]:],
            skip_special_tokens=True,
        )

        return response.strip()