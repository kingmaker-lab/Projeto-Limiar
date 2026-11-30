.PHONY: reproduce-all
reproduce-all:
	cd sapw && go test -count=1 ./...
	sha256sum -c research/SHA256SUMS
	@set -eu; out=$$(mktemp); trap 'rm -f "$$out"' EXIT; python3 -m ouroboros.phase2.avalanche > "$$out"; cmp "$$out" ouroboros/phase2/results/avalanche.json
	python3 experiments/checkpoint/adaptive.py --blocks 48 --mtbf .12 --max-kills 3
