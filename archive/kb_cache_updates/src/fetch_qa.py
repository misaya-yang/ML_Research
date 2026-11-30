"""Pinned extractive and NLI controls for deciding whether new evidence actually answers a cached question."""
import fetch_models
fetch_models.SPECS.update({
 "extractive":("deepset/minilm-uncased-squad2","934656cdda79824eabf503ed56e15c01ddbdbe3f","240478c7251d5e55be35feb47177054b960259b9328af662ea3cee87ce9755a6"),
 "nli":("cross-encoder/nli-deberta-v3-xsmall","a150876415327c80daeff35ca6f68f5ed8cf5c24","4e4fc4977f8d29d2a164255c8f69b9d6c158deeb309bb5e70445b94666ccd9e9")})

if __name__=="__main__":fetch_models.main()
