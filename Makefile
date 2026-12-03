.PHONY: reproduce-prometheus-paired
reproduce-prometheus-paired:
	@set -eu; root=experiments/checkpoint/paired; data=$$root/n4020; \
	(cd "$$data" && sha256sum -c SHA256SUMS); \
	out=$$(mktemp -d); trap 'rm -rf "$$out"' EXIT; \
	cp "$$data/pairs.jsonl.gz" "$$out/"; \
	python3 "$$root/analyze.py" "$$out"; \
	for file in cells.csv crossings.json diagnostics.json gain.svg; do cmp "$$out/$$file" "$$data/$$file"; done

.PHONY: reproduce-prometheus-factorial
reproduce-prometheus-factorial:
	@set -eu; root=experiments/checkpoint/factorial; data=$$root/n4020; \
	(cd "$$data" && sha256sum -c SHA256SUMS); \
	out=$$(mktemp -d); trap 'rm -rf "$$out"' EXIT; \
	cp "$$data/quartets.jsonl.gz" "$$out/"; \
	python3 "$$root/analyze.py" "$$out"; \
	for file in contrasts.csv arms.csv faults.csv diagnostics.json; do cmp "$$out/$$file" "$$data/$$file"; done
